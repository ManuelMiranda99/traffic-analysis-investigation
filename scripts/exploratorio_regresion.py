"""Ejercicio exploratorio (13-nov, sugerencia del curso): regresión sin rezagos vs. modelos de series de tiempo.

Regresión sin rezagos = el retraso de la franja objetivo se explica solo con variables conocidas de antemano
(ruta, hora, día de la semana, evento programado, día de pago); no usa lo observado en el día de pronóstico.
Por eso su pronóstico es el mismo para cualquier horizonte. Se compara contra HA (línea base oficial),
HA-pool, persistencia y LightGBM con rezagos.

Validación expandida: cada día de prueba (desde el 10-nov) se pronostica entrenando con todos los días anteriores.
Es formativo (no forma parte de los folds oficiales de F3/F4) y no cambia la configuración que se congela el 24-nov.

Uso: uv run --group analysis python scripts/exploratorio_regresion.py
"""
from __future__ import annotations

import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from traffic_gt.analysis.evaluate import forecast_table, metrics, summary_table
from traffic_gt.analysis.models import StepModel, get_model
from traffic_gt.analysis.splits import Fold, SeriesMatrix, shift_slots

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/tables/exploratorio_regresion.csv"
HORIZONS = [10, 15, 20, 30, 60]
FIRST_TEST = "2026-11-10"

warnings.filterwarnings("ignore")
d = pd.read_parquet(ROOT / "data/processed/dataset_modelo.parquet")
M = SeriesMatrix.from_panel(d)
R, D, S = M.Y.shape


def cube(col: str) -> np.ndarray:
    return SeriesMatrix.from_panel(d.assign(_v=d[col].astype(float)), value="_v").Y


X_EXO = {
    "route": np.broadcast_to(np.arange(R)[:, None, None], (R, D, S)).astype(float),
    "slot": np.broadcast_to(np.arange(S)[None, None, :], (R, D, S)).astype(float),
    "hour": np.broadcast_to((np.arange(S)[None, None, :] // 6), (R, D, S)).astype(float),
    "dow": np.broadcast_to(M.dow[None, :, None], (R, D, S)).astype(float),
    "evento_programado": cube("evento_programado"),
    "dia_pago": cube("dia_pago"),
}


class _Regresion(StepModel):
    feats = ["route", "slot", "dow", "evento_programado", "dia_pago"]

    def _X(self, days):
        return np.column_stack([X_EXO[f][:, days].ravel() for f in self.feats])

    def fit(self, M, fold):
        X, y = self._X(fold.train), M.Y[:, fold.train].ravel()
        ok = ~np.isnan(y)
        self.m_ = self._make().fit(self._enc(X[ok], fit=True), y[ok])
        return self

    def predict_steps(self, M, fold, max_step):
        pred = self.m_.predict(self._enc(self._X(fold.test))).reshape(R, len(fold.test), S)
        return {k: shift_slots(pred, k) for k in range(1, max_step + 1)}  # valor en o = pronóstico para o + k


class RegLineal(_Regresion):
    """Ridge con ruta × hora, ruta × dow, evento programado y día de pago (one-hot)."""
    name = "reg_lineal"

    def _make(self):
        return Ridge(alpha=1.0)

    def _enc(self, X, fit=False):
        df = pd.DataFrame(X, columns=self.feats)
        df["rh"] = df["route"].astype(int).astype(str) + "_" + (df["slot"] // 6).astype(int).astype(str)
        df["rd"] = df["route"].astype(int).astype(str) + "_" + df["dow"].astype(int).astype(str)
        Z = pd.get_dummies(df[["rh", "rd"]].astype(str))
        Z["evento_programado"] = df["evento_programado"].fillna(0)
        Z["dia_pago"] = df["dia_pago"].fillna(0)
        if fit:
            self.cols_ = Z.columns
        return Z.reindex(columns=self.cols_, fill_value=0).to_numpy(float)


class RegGBM(_Regresion):
    """LightGBM sin rezagos: ruta, franja, dow, evento programado y día de pago."""
    name = "reg_lightgbm"

    def _make(self):
        return lgb.LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=20,
                                 objective="l1", verbose=-1, random_state=0)

    def _enc(self, X, fit=False):
        return X


models = {n: get_model(n) for n in ["ha", "ha_pool", "persistencia", "gbm"]}
models["reg_lineal"], models["reg_lightgbm"] = RegLineal(), RegGBM()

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
