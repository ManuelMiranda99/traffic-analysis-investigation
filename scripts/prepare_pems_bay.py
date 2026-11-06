"""PEMS-BAY (ene-jun 2017) -> data/external/pems_bay/panel.parquet (esquema común, D-11).

"Gemelo estructural" de Guatemala: 10 rutas de ~9.5 km (5 autopistas × 2 sentidos), reagregadas a
10 min y 96 franjas lun-vie 05:00-20:50, sin feriados de EE. UU.

Entrada: data/external/pems_bay/raw/PEMS-BAY.csv (velocidad mph cada 5 min por sensor) y PEMS-BAY-META.csv
  (Zenodo 5146275, CC-BY-4.0).

Tiempo de viaje por ruta (celdas): cada sensor cubre desde el punto medio con su vecino anterior hasta el
punto medio con el siguiente; duration = Σ longitud_celda / velocidad. Velocidad 0 = sin dato (NaN).
Si falta un sensor en una lectura de 5 min, esa lectura de la ruta es NaN; la franja de 10 min es el
promedio de las lecturas disponibles (05:00 = promedio de 05:00 y 05:05).
Flujo libre = Σ longitud_celda / p95(velocidad del sensor), constante por ruta (solo práctica, Anexo B).

Uso: uv run --group analysis python scripts/prepare_pems_bay.py
"""

from pathlib import Path

import holidays
import numpy as np
import pandas as pd

from traffic_gt.analysis.panel import PANEL_COLUMNS, slot_grid, summary, validate_panel, weekdays

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/external/pems_bay"
OUT = BASE / "panel.parquet"
TZ = "America/Los_Angeles"
FREQ = 10
MPH_TO_MS = 0.44704
MILE_M = 1609.34

# (autopista, sentido, postmile absoluto inicial, final). Elegidos en la evaluación del 4-nov
# (scripts/external_eval/metr_pems/tramos_bay.py): ventanas de 6-10 km sin huecos > 2.5 km.
ROUTES = {
    "bay_85N": (85, "N", 7.97, 14.11),
    "bay_85S": (85, "S", 7.97, 14.11),
    "bay_101N": (101, "N", 390.29, 396.12),
    "bay_101S": (101, "S", 390.26, 396.15),
    "bay_280N": (280, "N", 0.18, 6.14),
    "bay_280S": (280, "S", 0.18, 6.08),
    "bay_680N": (680, "N", 0.24, 6.29),
    "bay_680S": (680, "S", 0.19, 6.04),
    "bay_880N": (880, "N", 0.31, 6.50),
    "bay_880S": (880, "S", 0.11, 6.00),
}


def main() -> None:
    meta = pd.read_csv(BASE / "raw/PEMS-BAY-META.csv")
    spd = pd.read_csv(BASE / "raw/PEMS-BAY.csv", index_col=0, parse_dates=True)
    spd.columns = spd.columns.astype(int)
    meta = meta[meta["sensor_id"].isin(spd.columns)]
    spd = spd.where(spd > 0)  # 0 = sin dato

    us_holidays = holidays.country_holidays("US", years=[2017])
    days = weekdays(spd.index.min().date(), spd.index.max().date(), exclude=us_holidays.keys())
    grid = slot_grid(days, FREQ, TZ)
    slots = grid["slot_local"].dt.tz_localize(None)

    parts = []
    for route_id, (fwy, d, pm0, pm1) in ROUTES.items():
        s = meta[(meta["Fwy"] == fwy) & (meta["Dir"] == d) & meta["Abs_PM"].between(pm0 - 0.01, pm1 + 0.01)]  # PM redondeados a 2 decimales
        s = s.sort_values("Abs_PM")
        pm = s["Abs_PM"].to_numpy() * MILE_M
        edges = np.concatenate([[pm[0]], (pm[1:] + pm[:-1]) / 2, [pm[-1]]])
        L = pd.Series(np.diff(edges), index=s["sensor_id"].to_numpy())
        v = spd[L.index] * MPH_TO_MS
        tt5 = (L / v).sum(axis=1, min_count=len(L))  # NaN si falta algún sensor
        tt10 = tt5.resample(f"{FREQ}min").mean().reindex(slots)
        corridor, direction = route_id[:-1], route_id[-1]
        p = grid.copy()
        p["duration_s"] = tt10.to_numpy()
        p["static_duration_s"] = float((L / (v.quantile(0.95))).sum())
        p["distance_m"] = float(L.sum())
        p["route_id"], p["corridor_id"], p["direction"] = route_id, corridor, direction
        parts.append(p)
        print(f"{route_id}: {len(L)} sensores, {L.sum() / 1000:.1f} km")

    panel = pd.concat(parts, ignore_index=True)
    panel["dataset"], panel["freq_min"] = "pems_bay", FREQ
    panel["delay_s"] = panel["duration_s"] - panel["static_duration_s"]
    panel = panel[PANEL_COLUMNS]
    validate_panel(panel)
    panel.to_parquet(OUT, index=False)
    print(f"{len(panel):,} filas | {len(days)} días hábiles ({days[0]:%Y-%m-%d} -> {days[-1]:%Y-%m-%d}) | {OUT.relative_to(ROOT)}")
    print(summary(panel).to_string())


if __name__ == "__main__":
    main()
