"""Recolector: consulta todas las rutas en Google y TomTom y guarda una línea por consulta.

Se ejecuta una vez por franja de 10 minutos (Cloud Scheduler -> Cloud Run Job).

Variables de entorno:
  GOOGLE_MAPS_API_KEY, TOMTOM_API_KEY, MAPBOX_ACCESS_TOKEN  llaves (en la nube: Secret Manager)
  PROVIDERS        lista separada por comas (default "google,tomtom")
  OUTPUT_BUCKET    bucket de GCS; si no existe, se escribe en ./data/raw
  CORRIDORS_PATH   default config/corridors.json

Salida: raw/date=YYYY-MM-DD/slot=HHMM_<epoch>.jsonl.gz (una línea por ruta y proveedor).
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from .providers import LatLng, Route, google_route, mapbox_route, tomtom_route

TZ = ZoneInfo("America/Guatemala")
SCHEMA_VERSION = 1
# Ventana de recolección: lunes a viernes, 05:00-20:59 hora de Guatemala.
WINDOW_START_H, WINDOW_END_H = 5, 21


def load_routes(path: str | Path) -> list[tuple[Route, dict]]:
    data = json.loads(Path(path).read_text())
    out = []
    for r in data["routes"]:
        route = Route(
            corridor_id=r["corridor_id"],
            direction=r["direction"],
            origin=LatLng(*r["origin"]),
            destination=LatLng(*r["destination"]),
            via=tuple(LatLng(*v) for v in r["via"]),
            supporting_points=tuple(tuple(p) for p in r["supporting_points"]),
        )
        out.append((route, r))
    return out


def in_window(now_local: datetime) -> bool:
    return now_local.weekday() < 5 and WINDOW_START_H <= now_local.hour < WINDOW_END_H


def collect(force: bool = False, dry_run: bool = False) -> int:
    now_utc = datetime.now(UTC)
    now_local = now_utc.astimezone(TZ)
    slot = now_local.replace(minute=now_local.minute - now_local.minute % 10, second=0, microsecond=0)

    if not force and not in_window(now_local):
        log("skip", reason="fuera de la ventana de recolección", local=now_local.isoformat())
        return 0

    providers = [p.strip() for p in os.environ.get("PROVIDERS", "google,tomtom").split(",") if p.strip()]
    routes = load_routes(os.environ.get("CORRIDORS_PATH", "config/corridors.json"))
    keys = {
        "google": os.environ.get("GOOGLE_MAPS_API_KEY", "").strip(),
        "tomtom": os.environ.get("TOMTOM_API_KEY", "").strip(),
        "mapbox": os.environ.get("MAPBOX_ACCESS_TOKEN", "").strip(),
    }
    for p in providers:
        if not keys.get(p):
            log("error", reason=f"falta la llave de {p}")
            return 2

    tasks = [(route, meta, p) for route, meta in routes for p in providers]
    if dry_run:
        log("dry_run", n_requests=len(tasks), slot=slot.isoformat())
        return 0

    def one(task):
        route, meta, provider = task
        t0 = time.monotonic()
        requested_at = datetime.now(UTC)
        try:
            if provider == "google":
                res = google_route(client, keys["google"], route)
            elif provider == "tomtom":
                res = tomtom_route(client, keys["tomtom"], route)
            else:
                res = mapbox_route(client, keys["mapbox"], route)
        except Exception as exc:  # error de red tras reintentos
            res = {
                "provider": provider,
                "ok": False,
                "http_status": None,
                "error": repr(exc)[:500],
                "raw": None,
            }
        return {
            "schema_version": SCHEMA_VERSION,
            "slot_local": slot.isoformat(),
            "requested_at_utc": requested_at.isoformat(),
            "latency_ms": round((time.monotonic() - t0) * 1000),
            "route_id": route.route_id,
            "corridor_id": route.corridor_id,
            "direction": route.direction,
            "reference_distance_m": meta["reference_distance_m"],
            **res,
        }

    with httpx.Client(timeout=httpx.Timeout(20.0, connect=10.0)) as client:
        with ThreadPoolExecutor(max_workers=10) as pool:
            records = list(pool.map(one, tasks))

    n_ok = sum(r["ok"] for r in records)
    dest = write(records, slot, now_utc)
    by_provider = {
        p: f"{sum(r['ok'] for r in records if r['provider'] == p)}/{sum(r['provider'] == p for r in records)}"
        for p in providers
    }
    log("done", slot=slot.isoformat(), ok=n_ok, total=len(records), by_provider=by_provider, dest=dest)
    for r in records:
        if not r["ok"]:
            log(
                "request_failed",
                route=r["route_id"],
                provider=r["provider"],
                status=r["http_status"],
                error=r.get("error"),
            )

    # Falla la ejecución (=> alerta) si algún proveedor falló en más de la mitad de sus rutas.
    for p in providers:
        rs = [r for r in records if r["provider"] == p]
        if sum(not r["ok"] for r in rs) > len(rs) / 2:
            return 1
    return 0


def write(records: list[dict], slot: datetime, now_utc: datetime) -> str:
    rel = f"raw/date={slot:%Y-%m-%d}/slot={slot:%H%M}_{int(now_utc.timestamp())}.jsonl.gz"
    payload = gzip.compress("\n".join(json.dumps(r, ensure_ascii=False) for r in records).encode())
    bucket = os.environ.get("OUTPUT_BUCKET")
    if bucket:
        from google.cloud import storage

        storage.Client().bucket(bucket).blob(rel).upload_from_string(payload, content_type="application/gzip")
        return f"gs://{bucket}/{rel}"
    path = Path("data") / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return str(path)


def log(event: str, **fields) -> None:
    # Una línea JSON por evento: Cloud Logging la interpreta como log estructurado.
    severity = "ERROR" if event in {"error", "request_failed"} else "INFO"
    print(json.dumps({"severity": severity, "event": event, **fields}, ensure_ascii=False), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="ignorar la ventana horaria")
    ap.add_argument("--dry-run", action="store_true", help="no consultar APIs")
    args = ap.parse_args()
    sys.exit(collect(force=args.force, dry_run=args.dry_run))


if __name__ == "__main__":
    main()
