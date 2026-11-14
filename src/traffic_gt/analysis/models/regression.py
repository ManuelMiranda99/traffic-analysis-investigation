"""Regresión sin rezagos (D-22): modelos de referencia frente al enfoque de series de tiempo.

El retraso de la franja objetivo se explica solo con variables conocidas de antemano: ruta, franja,
día de la semana y, si existen en `M.exog`, `evento_programado` y `dia_pago`. No usa nada de lo observado
en el día de pronóstico, así que el pronóstico es el mismo para cualquier horizonte (como el HA).
Sirven para medir cuánto aporta la información reciente (rezagos) comparando con LightGBM con rezagos.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from traffic_gt.analysis.models.base import StepModel
from traffic_gt.analysis.splits import Fold, SeriesMatrix, shift_slots

EXOG = ["evento_programado", "dia_pago"]
SLOTS_PER_HOUR = 6  # con franjas de 10 min


def _features(M: SeriesMatrix, days: np.ndarray) -> pd.DataFrame:
    R, S = len(M.routes), M.n_slots
    shape = (R, len(days), S)
    f = {
        "route": np.broadcast_to(np.arange(R)[:, None, None], shape),
        "slot": np.broadcast_to(np.arange(S)[None, None, :], shape),
        "dow": np.broadcast_to(M.dow[days][None, :, None], shape),
    }
    for c in EXOG:
        f[c] = np.nan_to_num(M.exog[c][:, days]) if c in M.exog else np.zeros(shape)
    return pd.DataFrame({k: np.asarray(v, dtype=float).ravel() for k, v in f.items()})


class _Regression(StepModel):
    def fit(self, M: SeriesMatrix, fold: Fold):
        X, y = _features(M, fold.train), M.Y[:, fold.train].ravel()
        ok = ~np.isnan(y)
        self.model_ = self._make().fit(self._encode(X[ok], M, fit=True), y[ok])
        return self

    def predict_steps(self, M: SeriesMatrix, fold: Fold, max_step: int):
        X = _features(M, fold.test)
        pred = self.model_.predict(self._encode(X, M)).reshape(len(M.routes), len(fold.test), M.n_slots)
        return {k: shift_slots(pred, k) for k in range(1, max_step + 1)}  # valor en o = pronóstico para o + k


class RegLinear(_Regression):
    """Ridge con efectos ruta × hora y ruta × día de la semana (one-hot) + exógenas."""

    name = "reg_lineal"

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha

    def _make(self):
        from sklearn.linear_model import Ridge

        return Ridge(alpha=self.alpha)

    def _encode(self, X: pd.DataFrame, M: SeriesMatrix, fit: bool = False) -> np.ndarray:
        r = X["route"].astype(int).astype(str)
        hour = (X["slot"] * M.freq_min // 60).astype(int).astype(str)
        Z = pd.get_dummies(pd.DataFrame({"rh": r + "_" + hour, "rd": r + "_" + X["dow"].astype(int).astype(str)}))
        for c in EXOG:
            Z[c] = X[c]
        if fit:
            self.columns_ = Z.columns
        return Z.reindex(columns=self.columns_, fill_value=0).to_numpy(float)

    def info(self):
        return {"alpha": self.alpha, "n_features": len(self.columns_)}


class RegGBM(_Regression):
    """LightGBM sin rezagos (ruta, franja, día de la semana + exógenas), pérdida L1."""

    name = "reg_lightgbm"

    def __init__(self, n_estimators: int = 300, learning_rate: float = 0.05, num_leaves: int = 31):
        self.params = dict(n_estimators=n_estimators, learning_rate=learning_rate, num_leaves=num_leaves)

    def _make(self):
        import lightgbm as lgb

        return lgb.LGBMRegressor(**self.params, min_child_samples=20, objective="l1", verbose=-1, random_state=0)

    def _encode(self, X: pd.DataFrame, M: SeriesMatrix, fit: bool = False) -> np.ndarray:
        return X.to_numpy(float)

    def info(self):
        return self.params
