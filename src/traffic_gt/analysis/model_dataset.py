"""Dataset único de modelado de Guatemala (D-19; feedback de la Actividad 04).

Una fila = una ruta (corredor × sentido) en una franja de 10 min de un día hábil. Llave: route_id × slot_local.
Es el único archivo que consumen los modelos (`run_backtest.py --dataset guatemala`) y el que se entrega.

Se arma a partir de `panel.parquet` (formato largo, una fila por proveedor) y del contexto versionado:
  - Google (fuente principal): duración, flujo libre, distancia, D1 (objetivo), TTI, D3 y banderas de QC.
  - TomTom: solo flujo libre (sin tráfico en vivo en Guatemala) y su bandera de desvío de ruta.
  - Mapbox: duración, tiempo típico, índices de congestión y bandera de desvío (concordancia).
  - Calendario (día de pago, Black Friday, feriado, vacaciones escolares), lluvia de la última hora
    completa ≤ t por corredor y banderas de eventos atípicos (D-18).

Los rezagos, promedios móviles y perfiles HA NO van en el archivo: se calculan dentro de cada fold
(`features.py`) para no filtrar información del conjunto de prueba.

Uso: uv run --group analysis python -m traffic_gt.analysis.model_dataset
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from traffic_gt.analysis.context import rain_at_slots
from traffic_gt.analysis.dataset import validate_gt_panel
from traffic_gt.analysis.panel import PANEL_COLUMNS, validate_panel

ROOT = Path(__file__).resolve().parents[3]
PANEL = ROOT / "data/processed/panel.parquet"
OUT = ROOT / "data/processed/dataset_modelo.parquet"
CTX = ROOT / "context"

KEY = ["route_id", "slot_local"]
PROGRAMADOS = {"cierre_obra", "evento_masivo"}  # D-18: conocidos de antemano → variable de LightGBM

GOOGLE_COLS = PANEL_COLUMNS + [
    "tti", "delay_tomtom_ff_s", "requested_at_utc", "qc_missing_reason", "qc_route_drift", "qc_outlier", "qc_late",
]
TOMTOM_COLS = {"static_duration_s": "tomtom_free_flow_s", "qc_route_drift": "tomtom_route_drift"}
MAPBOX_COLS = {
    "duration_s": "mapbox_duration_s",
    "typical_duration_s": "mapbox_typical_s",
    "delay_typical_s": "mapbox_delay_typical_s",
    "congestion_mean": "mapbox_congestion_mean",
    "congestion_high_share": "mapbox_congestion_high_share",
    "qc_route_drift": "mapbox_route_drift",
}
CAL_COLS = ["dia_pago", "black_friday", "feriado", "vacaciones_escolares"]
# D-21: periodos del día (hora de inicio inclusiva, hora de fin exclusiva)
PERIODOS = [("pico_am", "06:00", "11:00"), ("valle", "11:00", "16:00"), ("pico_pm", "16:00", "19:00")]
D3_EXCLUIDAS = {"c1_roosevelt_salida", "c3_aguilar_batres_entrada"}  # D-20: TomTom recorre otra ruta


def periodo(hhmm: pd.Series) -> pd.Series:
    out = pd.Series("resto", index=hhmm.index)
    for nombre, ini, fin in PERIODOS:
        out[(hhmm >= ini) & (hhmm < fin)] = nombre
    return out


def event_flags(df: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Banderas por fila: evento_atipico (cualquiera), evento_programado (obra o evento masivo) y tipo(s)."""
    fecha = df["slot_local"].dt.strftime("%Y-%m-%d")
    hhmm = df["slot_local"].dt.strftime("%H:%M")
    atip = pd.Series(False, index=df.index)
    prog = pd.Series(False, index=df.index)
    tipo = pd.Series("", index=df.index)
    for _, r in events.iterrows():
        m = (fecha == r["fecha"]) & (df["corridor_id"] == r["corridor_id"])
        if r.get("sentido") in ("entrada", "salida"):
            m &= df["direction"] == r["sentido"]
        if isinstance(r.get("hora_ini"), str) and r["hora_ini"]:
            m &= hhmm >= r["hora_ini"]
        if isinstance(r.get("hora_fin"), str) and r["hora_fin"]:
            m &= hhmm < r["hora_fin"]
        atip |= m
        if r["tipo"] in PROGRAMADOS:
            prog |= m
        tipo[m] = np.where(tipo[m] == "", r["tipo"], tipo[m] + ";" + r["tipo"])
    return pd.DataFrame({"evento_atipico": atip, "evento_programado": prog, "evento_tipo": tipo})


def build_model_dataset(panel: pd.DataFrame, calendar: pd.DataFrame, rain: pd.DataFrame | None,
                        events: pd.DataFrame, reviewed: pd.DataFrame) -> pd.DataFrame:
    by = {k: v for k, v in panel.groupby("provider")}
    d = by["google"][GOOGLE_COLS].copy()
    tt = by["tomtom"][KEY + list(TOMTOM_COLS)].rename(columns=TOMTOM_COLS)
    mb = by["mapbox"][KEY + list(MAPBOX_COLS)].rename(columns=MAPBOX_COLS)
    d = d.merge(tt, on=KEY, how="left").merge(mb, on=KEY, how="left")

    d["hora"] = d["slot_local"].dt.strftime("%H:%M")
    d["periodo"] = periodo(d["hora"])
    d["d3_valida"] = ~d["route_id"].isin(D3_EXCLUIDAS)
    fecha = d["slot_local"].dt.strftime("%Y-%m-%d")
    cal = calendar.set_index("fecha")[CAL_COLS]
    for c in CAL_COLS:
        d[c] = fecha.map(cal[c]).astype("Int8")
    d["lluvia_mm"] = rain_at_slots(d, rain).values if rain is not None else np.nan
    d = pd.concat([d, event_flags(d, events)], axis=1)
    # Bitácora revisada ese día (las filas sin revisar tienen evento_atipico = False por falta de información)
    ok = reviewed.loc[~reviewed["nota"].fillna("").str.contains("preliminar"), "fecha"]
    d["bitacora_revisada"] = fecha.isin(set(ok))
    return d.sort_values(KEY).reset_index(drop=True)


def validate_model_dataset(d: pd.DataFrame) -> None:
    validate_panel(d)
    assert not d.duplicated(KEY).any(), "llave route_id × slot_local duplicada"
    assert d["route_id"].nunique() == 10, "deben ser 10 rutas"
    assert d[CAL_COLS].notna().all().all(), "faltan días en context/calendario.csv"


def load_context() -> tuple[pd.DataFrame, pd.DataFrame | None, pd.DataFrame, pd.DataFrame]:
    cal = pd.read_csv(CTX / "calendario.csv", dtype={"fecha": str})
    rain_p = CTX / "lluvia_horaria.parquet"
    rain = pd.read_parquet(rain_p) if rain_p.exists() else None
    ev = pd.read_csv(CTX / "eventos_atipicos.csv", dtype=str)
    rev = pd.read_csv(CTX / "dias_revisados.csv", dtype=str)
    return cal, rain, ev, rev


def main() -> None:
    panel = pd.read_parquet(PANEL)
    validate_gt_panel(panel)
    d = build_model_dataset(panel, *load_context())
    validate_model_dataset(d)
    d.to_parquet(OUT, index=False)
    print(f"{len(d):,} filas ({d['date'].nunique()} días × 96 franjas × 10 rutas) × {d.shape[1]} columnas"
          f" | {OUT.relative_to(ROOT)}")
    print(f"D1 disponible: {d['delay_s'].notna().mean():.1%} | con evento: {d['evento_atipico'].sum()}"
          f" (programado {d['evento_programado'].sum()}) | lluvia disponible: {d['lluvia_mm'].notna().mean():.1%}")


if __name__ == "__main__":
    main()
