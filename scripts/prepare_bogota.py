"""Bogotá Bitcarrier (oct-nov 2022) -> data/external/bogota/panel.parquet (esquema común, D-11).

Entrada: data/external/bogota/raw/bitcarrier_2022_1{0,1}.csv
  (Secretaría Distrital de Movilidad, "Velocidades Bitcarrier", datos.movilidadbogota.gov.co).
Salida: 10 rutas (5 vías × 2 sentidos), 15 min, días hábiles sin festivos, 05:00-20:45.

Pseudo-retraso (plan, sección 5):
  duration_s        = Σ_tramos longitud / velocidad_promedio      (NaN si falta algún tramo)
  static_duration_s = Σ_tramos longitud / p95(velocidad del tramo)  (constante por ruta)
  delay_s           = duration_s − static_duration_s
El p95 se calcula sobre todo el periodo: aceptable porque Bogotá solo sirve para probar el pipeline
(Anexo B); con Guatemala el flujo libre lo da Google en cada consulta.

Uso: uv run --group analysis python scripts/prepare_bogota.py
"""

from pathlib import Path

import duckdb
import holidays
import pandas as pd

from traffic_gt.analysis.panel import PANEL_COLUMNS, slot_grid, summary, validate_panel, weekdays

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/external/bogota"
RAW = sorted((BASE / "raw").glob("bitcarrier_*.csv"))
CACHE = BASE / "processed/bitcarrier_oct_nov_2022.parquet"
OUT = BASE / "panel.parquet"
TZ = "America/Bogota"
FREQ = 15

# Cadenas de tramos (TID) en orden de recorrido. Elegidas en la evaluación del 4-nov
# (scripts/external_eval/bogota/): NQS a mano por completitud; el resto = cadena más larga por vía.
ROUTES = {
    "NQS_N": [1001212, 1000771, 1000769, 1001210, 1001207, 1001990, 1000767, 1001263, 1001261, 1001968],
    "NQS_S": [1001969, 1001260, 1001262, 1000766, 1000768, 1001991, 1001209, 1001208, 1000770, 1001211],
    "KR72_A": [1000320, 1000647, 1000652, 1001015, 1000649, 1001016, 1001019, 1001017, 1001875, 1001024,
               1001026, 1001028, 1001030, 1001250, 1002267, 1002419],
    "KR72_B": [1001031, 1001249, 1001029, 1001027, 1001025, 1001023, 1001874, 1001247, 1001248, 1000650,
               1000648, 1001014, 1000651, 1000321],
    "KR7_A": [1000218, 1000216, 1000204, 1000206, 1000336, 1001717, 1000208, 1000012, 1000019, 1000021,
              1000023, 1000063, 1000183, 1000016, 1000010, 1000008, 1000006, 1000004, 1000089, 1000091,
              1000093, 1000095, 1000188],
    "KR7_B": [1000096, 1000094, 1000092, 1000090, 1000003, 1000005, 1000007, 1000009, 1000015, 1000182,
              1000064, 1000024, 1000022, 1000020, 1000011, 1000209, 1000207, 1001716, 1000337, 1000205,
              1000215, 1000217],
    "CL80_A": [1000037, 1000983, 1000985, 1000987, 1002075, 1000989, 1000991, 1000993],
    "CL80_B": [1000994, 1000992, 1000990, 1000988, 1002074, 1000986, 1000984, 1000038],
    "AV.CARACAS_A": [1002345, 1000325, 1000323, 1000293, 1000291, 1000289, 1000287, 1000263, 1000272,
                     1000250, 1000248],
    "AV.CARACAS_B": [1000247, 1000249, 1000273, 1000262, 1000286, 1000288, 1000290, 1000292, 1000322,
                     1000324, 1002344],
}


def load_raw() -> pd.DataFrame:
    if not CACHE.exists():
        if not RAW:
            raise SystemExit(f"Faltan los CSV de Bitcarrier en {BASE / 'raw'}")
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        files = "[" + ",".join(f"'{f}'" for f in RAW) + "]"
        duckdb.connect().execute(f"""
            copy (select TID::INT tid, strptime(INICIO, '%m/%d/%Y %I:%M:%S %p') ts, DISTANCE::INT dist,
                         VEL_PROMEDIO::DOUBLE vp
                  from read_csv({files}, header=true, all_varchar=true))
            to '{CACHE}' (format parquet)""")
    tids = sorted({t for ids in ROUTES.values() for t in ids})
    return duckdb.connect().execute(
        f"select tid, ts, dist, vp from read_parquet('{CACHE}') where tid in ({','.join(map(str, tids))})"
    ).fetchdf()


def main() -> None:
    t = load_raw()
    t = t[t["vp"] > 0]
    t = t.drop_duplicates(["tid", "ts"])
    dist = t.dropna(subset=["dist"]).groupby("tid")["dist"].first().astype(float)

    co_holidays = holidays.country_holidays("CO", years=[2022])
    days = weekdays(t["ts"].min().date(), t["ts"].max().date(), exclude=co_holidays.keys())
    grid = slot_grid(days, FREQ, TZ)
    slots = grid["slot_local"].dt.tz_localize(None)
    t = t[t["ts"].isin(set(slots))]

    v95 = t.groupby("tid")["vp"].quantile(0.95)
    parts = []
    for route_id, ids in ROUTES.items():
        speed = t[t["tid"].isin(ids)].pivot_table(index="ts", columns="tid", values="vp").reindex(slots)
        speed = speed.reindex(columns=ids)
        L = dist.loc[ids]
        tt = (L / 1000) / speed * 3600  # segundos por tramo
        corridor, direction = route_id.rsplit("_", 1)
        p = grid.copy()
        p["duration_s"] = tt.sum(axis=1, min_count=len(ids)).to_numpy()
        p["static_duration_s"] = float(((L / 1000) / v95.loc[ids] * 3600).sum())
        p["distance_m"] = float(L.sum())
        p["route_id"], p["corridor_id"], p["direction"] = route_id, corridor, direction
        parts.append(p)

    panel = pd.concat(parts, ignore_index=True)
    panel["dataset"], panel["freq_min"] = "bogota", FREQ
    panel["delay_s"] = panel["duration_s"] - panel["static_duration_s"]
    panel = panel[PANEL_COLUMNS].astype({"duration_s": "float64", "delay_s": "float64"})
    validate_panel(panel)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(OUT, index=False)
    print(f"{len(panel):,} filas | {len(days)} días hábiles ({days[0]:%Y-%m-%d} -> {days[-1]:%Y-%m-%d}) | {OUT.relative_to(ROOT)}")
    print(summary(panel).to_string())


if __name__ == "__main__":
    main()
