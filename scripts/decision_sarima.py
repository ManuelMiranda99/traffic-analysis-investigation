"""Evidencia de la decisión D-23 (16-nov): SARIMA estacional vs. fallback con Fourier, con datos de Guatemala.

Validación expandida formativa (igual que `exploratorio_regresion.py`): cada día de prueba desde el 10-nov se
pronostica entrenando con todos los días hábiles anteriores. Corre también HA, persistencia, LightGBM y las
regresiones sin rezagos como referencia. No es un fold oficial y no cambia la configuración que se congela el 24-nov.

Salidas: reports/tables/decision_sarima.csv (MAE, RMSE, skill con IC bootstrap) y
reports/tables/decision_sarima_ajuste.json (tiempo de ajuste y convergencia por modelo y día).
Uso: uv run --group analysis python scripts/decision_sarima.py   (~20 min)
"""
from __future__ import annotations

import json
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from traffic_gt.analysis.evaluate import forecast_table, summary_table
from traffic_gt.analysis.models import get_model
from traffic_gt.analysis.splits import Fold, SeriesMatrix

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/tables/decision_sarima.csv"
OUT_FIT = ROOT / "reports/tables/decision_sarima_ajuste.json"
HORIZONS = [10, 15, 20, 30, 60]
FIRST_TEST = "2026-11-10"
LAST_TEST = "2026-11-13"  # datos disponibles el día de la decisión
MODELS = ["ha", "ha_pool", "persistencia", "sarima", "sarima_fourier", "gbm", "reg_lineal", "reg_lightgbm"]

warnings.filterwarnings("ignore")
d = pd.read_parquet(ROOT / "data/processed/dataset_modelo.parquet")
M = SeriesMatrix.from_panel(d, exog=["evento_programado", "dia_pago"])

tables, fit_info = [], {}
for t in np.flatnonzero((M.days >= FIRST_TEST) & (M.days <= LAST_TEST)):
    fold = Fold(f"{M.days[t]:%m-%d}", np.arange(t), np.array([t]))
    fold.check()
    preds = {}
    for n in MODELS:
        m = get_model(n)
        t0 = time.perf_counter()
        m.fit(M, fold)
        elapsed = time.perf_counter() - t0
        preds[n] = m.predict(M, fold, HORIZONS)
        if n.startswith("sarima"):
            inf = m.info()
            fit_info[f"{n}_{fold.name}"] = {k: v for k, v in inf.items() if k != "aic"} | {"fit_total_s": round(elapsed, 1)}
    tables.append(forecast_table(M, fold, preds, HORIZONS))
    print(f"test {M.days[t]:%Y-%m-%d} (train {t} días) listo", flush=True)

s = summary_table(pd.concat(tables, ignore_index=True), n_boot=500)
s.to_csv(OUT, index=False)
OUT_FIT.write_text(json.dumps(fit_info, indent=1, default=str) + "\n")
print(s.pivot(index="model", columns="horizon_min", values="skill_vs_ha").round(3).to_string())
print(f"-> {OUT.relative_to(ROOT)}, {OUT_FIT.relative_to(ROOT)}")
