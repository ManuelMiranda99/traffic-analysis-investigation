"""Selección de la configuración con el fold 1 (F3 tarea 2; se congela el 24-nov con el tag `config-frozen`).

Solo usa el fold 1 de Guatemala: entrenamiento 4–13 nov, prueba 16–20 nov. No toca días del fold 2.

1. SARIMA: grilla pequeña del orden no estacional con la parte estacional fija (0,1,1)_96 de D-23.
   Se elige por AIC total (suma de las 10 rutas) **en el entrenamiento**; el MAE en la prueba se reporta solo
   como referencia.
2. LightGBM: 12 combinaciones (num_leaves × min_data_in_leaf × objetivo nivel/residuo vs. HA).
   Se elige por el MAE medio de los horizontes 15, 30 y 60 min en la semana de prueba del fold 1.

Salidas: reports/tables/fold1_sarima_aic.csv y reports/tables/fold1_gbm_grid.csv.
Uso: uv run --group analysis python scripts/seleccion_fold1.py [--solo sarima|gbm]
"""
from __future__ import annotations

import argparse
import itertools
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from traffic_gt.analysis.evaluate import forecast_table, metrics
from traffic_gt.analysis.models import get_model
from traffic_gt.analysis.splits import SeriesMatrix, guatemala_folds

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports/tables"
HORIZONS = [15, 30, 60]
SARIMA_ORDERS = [(1, 0, 0), (1, 0, 1), (2, 0, 0), (2, 0, 1)]
GBM_GRID = [
    {"num_leaves": nl, "min_data_in_leaf": md, "target": tg}
    for nl, md, tg in itertools.product([7, 15, 31], [30, 60], ["level", "residual"])
]

warnings.filterwarnings("ignore")


def load() -> tuple[SeriesMatrix, object]:
    d = pd.read_parquet(ROOT / "data/processed/dataset_modelo.parquet")
    M = SeriesMatrix.from_panel(d, exog=["evento_programado", "dia_pago", "evento_atipico", "bitacora_revisada"])
    fold = guatemala_folds(M.days)[0]
    assert fold.name == "fold1" and M.days[fold.test[-1]] <= pd.Timestamp("2026-11-20"), "solo fold 1"
    return M, fold


def mae_by_h(M, fold, preds) -> pd.DataFrame:
    df = forecast_table(M, fold, preds, HORIZONS)
    return metrics(df)


def sarima(M, fold) -> pd.DataFrame:
    rows = []
    for order in SARIMA_ORDERS:
        t0 = time.perf_counter()
        m = get_model("sarima", order=order).fit(M, fold)
        inf = m.info()
        res = mae_by_h(M, fold, {"sarima": m.predict(M, fold, HORIZONS)})
        row = {"order": str(order), "seasonal_order": "(0, 1, 1, 96)", "aic_total": round(sum(inf["aic"].values()), 1),
               "rutas_sin_convergencia": len(inf["rutas_sin_convergencia"]), "segundos": round(time.perf_counter() - t0)}
        row |= {f"mae_h{h}": round(v, 3) for h, v in zip(res["horizon_min"], res["mae_min"], strict=True)}
        rows.append(row)
        print(row, flush=True)
    out = pd.DataFrame(rows).sort_values("aic_total")
    out.to_csv(TABLES / "fold1_sarima_aic.csv", index=False)
    return out


def gbm(M, fold) -> pd.DataFrame:
    rows = []
    for cfg in GBM_GRID:
        t0 = time.perf_counter()
        params = {k: v for k, v in cfg.items() if k != "target"}
        m = get_model("gbm", params=params, target=cfg["target"]).fit(M, fold)
        res = mae_by_h(M, fold, {"gbm": m.predict(M, fold, HORIZONS)})
        row = cfg | {f"mae_h{h}": round(v, 3) for h, v in zip(res["horizon_min"], res["mae_min"], strict=True)}
        row["mae_medio"] = round(float(res["mae_min"].mean()), 3)
        row["segundos"] = round(time.perf_counter() - t0)
        rows.append(row)
        print(row, flush=True)
    out = pd.DataFrame(rows).sort_values("mae_medio")
    out.to_csv(TABLES / "fold1_gbm_grid.csv", index=False)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo", choices=["sarima", "gbm"])
    a = ap.parse_args()
    M, fold = load()
    if a.solo != "gbm":
        print(sarima(M, fold).to_string(index=False))
    if a.solo != "sarima":
        print(gbm(M, fold).to_string(index=False))
