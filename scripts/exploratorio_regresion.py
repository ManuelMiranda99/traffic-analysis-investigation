"""Ejercicio exploratorio (13-nov, sugerencia del curso): regresión sin rezagos vs. modelos de series de tiempo.

Regresión sin rezagos = el retraso de la franja objetivo se explica solo con variables conocidas de antemano
(ruta, hora, día de la semana, evento programado, día de pago); no usa lo observado en el día de pronóstico.
Por eso su pronóstico es el mismo para cualquier horizonte. Se compara contra HA (línea base oficial),
HA-pool, persistencia y LightGBM con rezagos.

Validación expandida: cada día de prueba (desde el 10-nov) se pronostica entrenando con todos los días anteriores.
Es formativo (no forma parte de los folds oficiales de F3/F4) y no cambia la configuración que se congela el 24-nov.

Los modelos de regresión viven en `models/regression.py` (D-22) y también corren en `run_backtest.py`.
Uso: uv run --group analysis python scripts/exploratorio_regresion.py
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from traffic_gt.analysis.evaluate import forecast_table, metrics, summary_table
from traffic_gt.analysis.models import get_model
from traffic_gt.analysis.splits import Fold, SeriesMatrix

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/tables/exploratorio_regresion.csv"
HORIZONS = [10, 15, 20, 30, 60]
FIRST_TEST = "2026-11-10"

warnings.filterwarnings("ignore")
d = pd.read_parquet(ROOT / "data/processed/dataset_modelo.parquet")
M = SeriesMatrix.from_panel(d, exog=["evento_programado", "dia_pago"])
models = {n: get_model(n) for n in ["ha", "ha_pool", "persistencia", "gbm", "reg_lineal", "reg_lightgbm"]}

tables = []
for t in np.flatnonzero(M.days >= FIRST_TEST):
    full = ~np.isnan(M.Y[:, t]).all()
    if not full:
        continue
    fold = Fold(f"{M.days[t]:%m-%d}", np.arange(t), np.array([t]))
    fold.check()
    preds = {n: m.fit(M, fold).predict(M, fold, HORIZONS) for n, m in models.items()}
    tables.append(forecast_table(M, fold, preds, HORIZONS))
    print(f"test {M.days[t]:%Y-%m-%d} (train {t} días) listo")

df = pd.concat(tables, ignore_index=True)
s = summary_table(df, n_boot=500)
s.to_csv(OUT, index=False)
pd.set_option("display.width", 200)
print("\nMAE (min)")
print(s.pivot(index="model", columns="horizon_min", values="mae_min").round(2).sort_values(10).to_string())
print("\nSkill vs HA (1 − MAE/MAE_HA)")
print(s.pivot(index="model", columns="horizon_min", values="skill_vs_ha").round(3).to_string())
p = metrics(df[df.horizon_min == 30], ["period"]).pivot(index="model", columns="period", values="mae_min")
print("\nMAE a 30 min por periodo (min)\n", p.round(2).to_string())
print(f"\n-> {OUT.relative_to(ROOT)}")
