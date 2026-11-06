"""Panel de Guatemala (F1, tarea 1; promesas P1, P10).

Convierte `data/processed/observations.parquet` (una fila por consulta) en una malla completa
días hábiles × 96 franjas × 10 rutas × proveedor, con el esquema común de `panel.py` (D-13) más
columnas de proveedor, variables de retraso y banderas de calidad.

Huecos (`duration_s` = NaN) y su motivo en `qc_missing_reason`:
  antes_del_inicio  la franja es anterior a la primera consulta de ese proveedor (Google/TomTom
                    4-nov 18:50, Mapbox 4-nov 20:30). No cuenta contra la completitud.
  job_no_corrio     no hay ninguna consulta de ningún proveedor en esa franja.
  request_failed    hubo consulta, pero falló (http != 200, ok = False o sin duración).

Banderas (no modifican los valores; cada análisis decide qué hacer con ellas):
  qc_route_drift    distancia > 3 % distinta de la mediana de la ruta (por proveedor).
  qc_outlier        duración > 3 × flujo libre (Google/TomTom; Mapbox contra su tiempo típico)
                    o > p99.5 de la ruta. El p99.5 usa todo el periodo: es una bandera de QC,
                    no una variable de los modelos.
  qc_late           la consulta salió > 3 min después del inicio de la franja.

Variables de retraso (s):
  delay_s           D1 = duration_s − static_duration_s (principal; Google).
  tti               duration_s / static_duration_s.
  delay_tomtom_ff_s D3 = duración de Google − flujo libre de TomTom en la misma franja (filas Google).
  delay_typical_s   Mapbox: duration_s − typical_duration_s.
  D2 (duración − p05 de entrenamiento) se agrega con `add_d2`, solo con días de entrenamiento.

Uso: uv run --group analysis python -m traffic_gt.analysis.dataset
"""

from __future__ import annotations

import json
from pathlib import Path

import holidays
import numpy as np
import pandas as pd

from traffic_gt.analysis.panel import PANEL_COLUMNS, slot_grid, slots_per_day, validate_panel, weekdays

ROOT = Path(__file__).resolve().parents[3]
OBS = ROOT / "data/processed/observations.parquet"
OUT = ROOT / "data/processed/panel.parquet"
CORRIDORS = ROOT / "config/corridors.json"

TZ = "America/Guatemala"
FREQ = 10
STUDY_START = "2026-11-04"
PROVIDERS = ("google", "tomtom", "mapbox")

DRIFT_TOL = 0.03
OUTLIER_FF_MULT = 3.0
OUTLIER_Q = 0.995
LATE_S = 180

EXTRA_COLUMNS = [
    "provider",
    "requested_at_utc",
    "lateness_s",
    "typical_duration_s",
    "congestion_known_share",
    "congestion_mean",
    "congestion_high_share",
    "tti",
    "delay_tomtom_ff_s",
    "delay_typical_s",
    "qc_missing_reason",
    "qc_route_drift",
    "qc_outlier",
    "qc_late",
]


def route_meta() -> pd.DataFrame:
    routes = json.loads(CORRIDORS.read_text())["routes"]
    return pd.DataFrame(
        {"route_id": f"{r['corridor_id']}_{r['direction']}", "corridor_id": r["corridor_id"], "direction": r["direction"]}
        for r in routes
    )


def study_days(obs: pd.DataFrame, end=None, now: pd.Timestamp | None = None) -> list[pd.Timestamp]:
    """Días hábiles desde STUDY_START hasta `end` (por defecto, el último día ya terminado), sin feriados."""
    if end is None:
        now = now or pd.Timestamp.now(tz=TZ)
        last_obs = obs["slot_local"].max().tz_convert(TZ).normalize().tz_localize(None)
        today = now.tz_convert(TZ).tz_localize(None)
        # Un día cuenta cuando ya pasó su última franja (20:50) + 10 min.
        end = last_obs if today >= last_obs + pd.Timedelta("21:00:00") else last_obs - pd.Timedelta(days=1)
    years = range(pd.Timestamp(STUDY_START).year, pd.Timestamp(end).year + 1)
    feriados = holidays.country_holidays("GT", years=list(years))
    return weekdays(STUDY_START, end, exclude=list(feriados))


def build_panel(obs: pd.DataFrame, days: list[pd.Timestamp] | None = None) -> pd.DataFrame:
    """Malla completa ruta × franja × proveedor con banderas de QC y variables de retraso."""
    obs = obs.copy()
    obs["slot_local"] = obs["slot_local"].dt.tz_convert(TZ)
    off = obs["slot_local"].dt.minute % FREQ + obs["slot_local"].dt.second
    assert (off == 0).all(), "hay slot_local que no caen en la malla de 10 min"
    days = days if days is not None else study_days(obs)

    grid = slot_grid(days, FREQ, TZ)
    meta = route_meta()
    prov = pd.DataFrame({"provider": list(PROVIDERS)})
    g = grid.merge(meta, how="cross").merge(prov, how="cross")

    keep = [
        "slot_local", "route_id", "provider", "requested_at_utc", "ok", "http_status", "duration_s",
        "static_duration_s", "distance_m", "typical_duration_s", "congestion_known_share",
        "congestion_mean", "congestion_high_share",
    ]
    o = obs[[c for c in keep if c in obs.columns]].drop_duplicates(["slot_local", "route_id", "provider"])
    p = g.merge(o, on=["slot_local", "route_id", "provider"], how="left")

    # Valores de consultas fallidas -> NaN (si el proveedor devolvió algo parcial, no se usa).
    failed = p["requested_at_utc"].notna() & ~(p["ok"].fillna(False).astype(bool) & p["duration_s"].notna())
    p.loc[failed, ["duration_s", "static_duration_s", "distance_m", "typical_duration_s"]] = np.nan

    # Motivo del hueco
    start = p["provider"].map(obs.groupby("provider")["slot_local"].min())
    slot_ran = p["slot_local"].isin(set(obs["slot_local"]))
    reason = pd.Series(pd.NA, index=p.index, dtype="string")
    reason[p["requested_at_utc"].isna() & ~slot_ran] = "job_no_corrio"
    reason[p["requested_at_utc"].isna() & slot_ran] = "request_failed"  # el job corrió pero no hay fila
    reason[failed] = "request_failed"
    reason[p["slot_local"] < start] = "antes_del_inicio"
    p["qc_missing_reason"] = reason

    # Puntualidad
    p["lateness_s"] = (p["requested_at_utc"] - p["slot_local"].dt.tz_convert("UTC")).dt.total_seconds()
    p["qc_late"] = p["lateness_s"] > LATE_S

    # Deriva de ruta
    med = p.groupby(["route_id", "provider"])["distance_m"].transform("median")
    p["qc_route_drift"] = (p["distance_m"] / med - 1).abs() > DRIFT_TOL

    # Outliers
    ff = p["static_duration_s"].where(p["provider"] != "mapbox", p["typical_duration_s"])
    q = p.groupby(["route_id", "provider"])["duration_s"].transform(lambda s: s.quantile(OUTLIER_Q))
    p["qc_outlier"] = (p["duration_s"] > OUTLIER_FF_MULT * ff) | (p["duration_s"] > q)

    # Retrasos
    p["delay_s"] = p["duration_s"] - p["static_duration_s"]
    p["tti"] = p["duration_s"] / p["static_duration_s"]
    p["delay_typical_s"] = p["duration_s"] - p["typical_duration_s"]
    tt_ff = p.loc[p["provider"] == "tomtom", ["route_id", "slot_local", "static_duration_s"]].rename(
        columns={"static_duration_s": "_tt_ff"}
    )
    p = p.merge(tt_ff, on=["route_id", "slot_local"], how="left")
    p["delay_tomtom_ff_s"] = (p["duration_s"] - p["_tt_ff"]).where(p["provider"] == "google")

    p["dataset"] = "guatemala"
    p["freq_min"] = FREQ
    for c in EXTRA_COLUMNS:
        if c not in p.columns:
            p[c] = np.nan
    out = p[PANEL_COLUMNS + EXTRA_COLUMNS].sort_values(["provider", "route_id", "slot_local"])
    return out.reset_index(drop=True)


def validate_gt_panel(panel: pd.DataFrame) -> None:
    """validate_panel por proveedor + reglas propias de Guatemala."""
    for prov, sub in panel.groupby("provider"):
        validate_panel(sub)
    assert set(panel["provider"]) == set(PROVIDERS), "faltan proveedores"
    assert panel["route_id"].nunique() == 10, "deben ser 10 rutas"
    sin_motivo = panel["duration_s"].isna() & panel["qc_missing_reason"].isna()
    assert not sin_motivo.any(), f"{int(sin_motivo.sum())} huecos sin motivo"
    con_motivo = panel["duration_s"].notna() & panel["qc_missing_reason"].notna()
    assert not con_motivo.any(), "hay filas con dato y motivo de hueco"


def add_d2(panel: pd.DataFrame, train_days, q: float = 0.05) -> pd.DataFrame:
    """D2 = duration_s − p05 de la duración por ruta × proveedor, calculado SOLO con `train_days`."""
    train = pd.DatetimeIndex(pd.to_datetime(list(train_days))).normalize()
    base = (
        panel[panel["date"].isin(train)]
        .groupby(["route_id", "provider"])["duration_s"]
        .quantile(q)
        .rename("_p05")
    )
    out = panel.join(base, on=["route_id", "provider"])
    out["delay_p05_s"] = out["duration_s"] - out.pop("_p05")
    return out


def quality_table(panel: pd.DataFrame) -> pd.DataFrame:
    """Completitud y banderas por proveedor × día (sin contar franjas antes del inicio)."""
    p = panel[panel["qc_missing_reason"].ne("antes_del_inicio").fillna(True)]
    g = p.groupby(["provider", "date"])
    return pd.DataFrame(
        {
            "celdas": g.size(),
            "completitud": g["duration_s"].apply(lambda s: s.notna().mean()),
            "job_no_corrio": g["qc_missing_reason"].apply(lambda s: (s == "job_no_corrio").sum()),
            "request_failed": g["qc_missing_reason"].apply(lambda s: (s == "request_failed").sum()),
            "route_drift": g["qc_route_drift"].sum(),
            "outlier": g["qc_outlier"].sum(),
            "late": g["qc_late"].sum(),
        }
    ).reset_index()


def main() -> None:
    obs = pd.read_parquet(OBS)
    panel = build_panel(obs)
    validate_gt_panel(panel)
    panel.to_parquet(OUT, index=False)
    days = panel["date"].nunique()
    print(f"{len(panel):,} filas | {days} días × {slots_per_day(FREQ)} franjas × 10 rutas × "
          f"{panel['provider'].nunique()} proveedores | {OUT.relative_to(ROOT)}")
    pd.set_option("display.width", 200)
    qt = quality_table(panel)
    qt["date"] = qt["date"].dt.strftime("%Y-%m-%d")
    print(qt.to_string(index=False))


if __name__ == "__main__":
    main()
