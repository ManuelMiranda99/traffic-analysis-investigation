"""Construye config/corridors.json a partir de config/corridor_seeds.yaml.

Para cada corredor:
1. Calcula la ruta de entrada en Google sin tráfico (SKU Essentials) y toma su polilínea.
2. Fija la ruta con 3 puntos intermedios (25 %, 50 %, 75 %) que llevan rumbo, para que
   Google no cambie de calle en hora pico.
3. Construye la salida invirtiendo la geometría (los rumbos se invierten), recalcula
   y vuelve a muestrear los intermedios sobre la polilínea real de salida.
4. Guarda la geometría decimada (puntos de apoyo) para que TomTom recorra el mismo trayecto.

Uso: GOOGLE_MAPS_API_KEY=... uv run python scripts/build_corridors.py
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import httpx
import yaml

from traffic_gt.geo import (
    bearing_deg,
    cumulative,
    decimate,
    decode_polyline,
    offset_point,
    point_at_fraction,
)
from traffic_gt.providers import LatLng, Route, google_route

ROOT = Path(__file__).resolve().parents[1]
FRACTIONS = (0.25, 0.5, 0.75)
OFFSETS_M = (None, 0, 12, 25, 40)  # None = sin intermedios (ruta natural)


def salida_candidate(cid: str, p_in, off: float | None) -> Route:
    rev = list(reversed(p_in))

    def shifted(i_prev: int, i: int) -> tuple[float, float]:
        # rumbo de la entrada en ese punto; izquierda = rumbo - 90
        hdg_in = bearing_deg(p_in[i_prev], p_in[i])
        return offset_point(p_in[i], hdg_in - 90, off or 0)

    n = len(p_in)
    o = shifted(n - 2, n - 1)
    d = shifted(0, 1) if off else p_in[0]
    vias = []
    if off is not None:
        for f in FRACTIONS:
            (lat, lng), hdg = point_at_fraction(rev, f)
            # localizar el índice en la entrada para conocer su rumbo
            j = min(range(1, n), key=lambda k: (p_in[k][0] - lat) ** 2 + (p_in[k][1] - lng) ** 2)
            vlat, vlng = shifted(j - 1, j)
            vias.append(LatLng(vlat, vlng, round(hdg)))
    return Route(cid, "salida", LatLng(*o), LatLng(*d), tuple(vias))


def count_uturns(r: dict) -> int:
    n = 0
    for leg in r["raw"]["routes"][0]["legs"]:
        for st in leg.get("steps", []):
            txt = st.get("navigationInstruction", {}).get("instructions", "").lower()
            man = st.get("navigationInstruction", {}).get("maneuver", "")
            if "vuelta en u" in txt or "UTURN" in man:
                n += 1
    return n


def run(client, key, route: Route) -> tuple[dict, list[tuple[float, float]]]:
    r = google_route(client, key, route, traffic=False, probe=True)
    if not r["ok"]:
        raise SystemExit(f"{route.route_id}: {r['http_status']} {r['error']}")
    poly = decode_polyline(r["raw"]["routes"][0]["polyline"]["encodedPolyline"])
    return r, poly


def pinned(cid: str, direction: str, poly) -> Route:
    vias = []
    for f in FRACTIONS:
        (lat, lng), hdg = point_at_fraction(poly, f)
        vias.append(LatLng(round(lat, 5), round(lng, 5), round(hdg)))
    o, d = poly[0], poly[-1]
    return Route(
        cid,
        direction,
        LatLng(round(o[0], 5), round(o[1], 5), round(bearing_deg(poly[0], poly[1]))),
        LatLng(round(d[0], 5), round(d[1], 5), round(bearing_deg(poly[-2], poly[-1]))),
        tuple(vias),
    )


def roads(r: dict) -> str:
    """Resumen legible: km por instrucción de los pasos largos."""
    parts = []
    for leg in r["raw"]["routes"][0]["legs"]:
        for st in leg.get("steps", []):
            d = st.get("distanceMeters", 0)
            if d >= 500:
                txt = st.get("navigationInstruction", {}).get("instructions", "")
                txt = re.sub(r"\s+", " ", txt)[:80]
                parts.append(f"{d / 1000:.1f} km «{txt}»")
    return " | ".join(parts)


def main() -> None:
    key = os.environ["GOOGLE_MAPS_API_KEY"]
    seeds = yaml.safe_load((ROOT / "config/corridor_seeds.yaml").read_text())["corridors"]
    out = []
    with httpx.Client(timeout=30) as c:
        for s in seeds:
            cid = s["id"]
            seed = Route(
                cid,
                "entrada",
                LatLng.parse(s["origin"]),
                LatLng.parse(s["destination"]),
                tuple(LatLng.parse(v) for v in s.get("via", [])),
            )
            _, p_seed = run(c, key, seed)
            r_in, p_in = run(c, key, pinned(cid, "entrada", p_seed))
            route_in = pinned(cid, "entrada", p_in)

            # Salida: se prueban candidatos y se elige el que no tiene vueltas en U y cuya
            # longitud se parece más a la de la entrada. Los puntos de la entrada están en el
            # carril de entrada; para la salida se desplazan a la izquierda (tránsito por la
            # derecha => el carril contrario queda a la izquierda).
            best = None
            for off in OFFSETS_M:
                cand = salida_candidate(cid, p_in, off)
                try:
                    _, p0 = run(c, key, cand)
                    r_o, p_o = run(c, key, pinned(cid, "salida", p0))
                except SystemExit as exc:
                    print("   candidato descartado:", exc)
                    continue
                uturns = count_uturns(r_o)
                ratio = r_o["distance_m"] / r_in["distance_m"]
                score = (uturns, abs(ratio - 1))
                print(
                    f"   salida offset={off!s:>4} m -> {r_o['distance_m'] / 1000:.1f} km, vueltas en U={uturns}"
                )
                if best is None or score < best[0]:
                    best = (score, r_o, p_o, off)
            _, r_out, p_out, chosen_off = best
            trim = s.get("salida_trim_end_m")
            if trim:  # quitar un retorno/vuelta en U al final de la salida
                acc = cumulative(p_out)
                cut = next(i for i, a in enumerate(acc) if a >= acc[-1] - trim)
                r_out, p_out = run(c, key, pinned(cid, "salida", p_out[: cut + 1]))
            route_out = pinned(cid, "salida", p_out)

            for direction, route, r, poly in (
                ("entrada", route_in, r_in, p_in),
                ("salida", route_out, r_out, p_out),
            ):
                km = r["distance_m"] / 1000
                print(f"\n{cid}/{direction}: {km:.1f} km, {r['static_duration_s'] / 60:.1f} min sin tráfico")
                print("   ", roads(r))
                if direction == "salida":
                    print(f"    (offset elegido: {chosen_off})")
                out.append(
                    {
                        "route_id": route.route_id,
                        "corridor_id": cid,
                        "corridor_name": s["name"],
                        "direction": direction,
                        "origin": [route.origin.lat, route.origin.lng, route.origin.heading],
                        "destination": [
                            route.destination.lat,
                            route.destination.lng,
                            route.destination.heading,
                        ],
                        "via": [[v.lat, v.lng, v.heading] for v in route.via],
                        "reference_distance_m": r["distance_m"],
                        "reference_static_duration_s": r["static_duration_s"],
                        "supporting_points": [[round(a, 5), round(b, 5)] for a, b in decimate(poly, 150)],
                    }
                )
    path = ROOT / "config/corridors.json"
    path.write_text(json.dumps({"routes": out}, ensure_ascii=False, indent=1))
    print(f"\nGuardado {path.relative_to(ROOT)} ({len(out)} rutas)")


if __name__ == "__main__":
    main()
