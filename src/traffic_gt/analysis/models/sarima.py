"""SARIMA por ruta (plan 4.3; promesa P5) y fallback con estacionalidad determinística (Fourier).

- Serie "laboral": los días hábiles se concatenan (S franjas por día); el periodo estacional es S
  (96 con 10 min, 64 con 15 min). La diferencia estacional D=1 compara con la misma franja del día
  hábil anterior y absorbe el salto noche / fin de semana. Los huecos quedan como NaN (Kalman).
- Los parámetros se estiman una vez por fold con el entrenamiento. En la prueba se filtra la serie
  completa con esos parámetros fijos (sin reestimar) y, desde el estado filtrado en cada origen t,
  se proyecta k pasos: ŷ(t+k) = d(t+k) + Z (T^k a(t|t) + Σ_{j<k} T^j c). Es el pronóstico exacto del
  modelo con información ≤ t, para todos los orígenes a la vez.
- Fallback (evaluado y descartado el 16-nov, D-23): ARMA(p,q) con regresores de Fourier de periodo S (K armónicos) y
  dummies de día de la semana: "SARIMAX con estacionalidad determinística".
"""

from __future__ import annotations

import time
import warnings

import numpy as np
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from statsmodels.tsa.statespace.sarimax import SARIMAX

from traffic_gt.analysis.models.base import StepModel
from traffic_gt.analysis.splits import Fold, SeriesMatrix


def _project(res, idx: np.ndarray, max_step: int) -> dict[int, np.ndarray]:
    """Pronósticos k = 1..max_step desde los orígenes `idx` (posiciones en la serie filtrada)."""
    fr = res.filter_results
    T = fr.transition[:, :, 0]
    Z = fr.design[:, :, 0]
    assert fr.state_intercept.shape[1] == 1, "state_intercept variable en el tiempo: no soportado"
    c = fr.state_intercept[:, 0]
    d = fr.obs_intercept  # (1, 1) constante o (1, nobs) si hay regresores
    A = fr.filtered_state[:, idx]
    n = d.shape[1]
    out = {}
    for k in range(1, max_step + 1):
        A = T @ A + c[:, None]
        dk = d[0, 0] if n == 1 else d[0, np.minimum(idx + k, n - 1)]
        out[k] = (Z @ A)[0] + dk
    return out


class Sarima(StepModel):
    name = "sarima"

    def __init__(self, order=(1, 0, 1), seasonal_order=(0, 1, 1), maxiter: int = 50):
        self.order = order
        self.seasonal_order = seasonal_order
        self.maxiter = maxiter
        self._info = {}

    def _model(self, y: np.ndarray, S: int, exog=None):
        P, D, Q = self.seasonal_order
        return SARIMAX(y, exog=exog, order=self.order, seasonal_order=(P, D, Q, S),
                       concentrate_scale=True)

    def _exog(self, M: SeriesMatrix, day_idx: np.ndarray):
        return None

    def fit(self, M: SeriesMatrix, fold: Fold):
        S = M.n_slots
        self.params_, fit_s, conv, aic = [], [], [], []
        for r in range(len(M.routes)):
            y = M.Y[r, fold.train].ravel() / 60  # minutos: mejor escala numérica
            t0 = time.perf_counter()
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always", ConvergenceWarning)
                res = self._model(y, S, self._exog(M, fold.train)).fit(disp=False, maxiter=self.maxiter)
            fit_s.append(time.perf_counter() - t0)
            conv.append(not any(issubclass(x.category, ConvergenceWarning) for x in w)
                        and res.mle_retvals.get("converged", True))
            aic.append(float(res.aic))
            self.params_.append(res.params)
        self._info = {"fit_s_por_ruta_max": round(max(fit_s), 1), "fit_s_por_ruta_media": round(float(np.mean(fit_s)), 1),
                      "rutas_sin_convergencia": [M.routes[i] for i, ok in enumerate(conv) if not ok],
                      "aic": dict(zip(M.routes, np.round(aic, 1), strict=True)),
                      "order": self.order, "seasonal_order": self.seasonal_order}
        return self

    def predict_steps(self, M: SeriesMatrix, fold: Fold, max_step: int):
        S = M.n_slots
        days = np.arange(fold.test.max() + 1)  # todo lo anterior + semana de prueba, en orden
        pos = np.searchsorted(days, fold.test)
        idx = (pos[:, None] * S + np.arange(S)[None, :]).ravel()  # orígenes en la serie concatenada
        out = {k: np.full((len(M.routes), len(fold.test), S), np.nan) for k in range(1, max_step + 1)}
        exog = self._exog(M, days)
        for r in range(len(M.routes)):
            y = M.Y[r, days].ravel() / 60
            res = self._model(y, S, exog).filter(self.params_[r])
            for k, v in _project(res, idx, max_step).items():
                out[k][r] = v.reshape(len(fold.test), S) * 60
        return out

    def info(self):
        return self._info


class SarimaFourier(Sarima):
    """ARMA(p,q) + Fourier(periodo S, K armónicos) + dummies de dow (sin diferencia estacional)."""

    name = "sarima_fourier"

    def __init__(self, order=(1, 0, 1), K: int = 6, maxiter: int = 100):
        super().__init__(order=order, seasonal_order=(0, 0, 0), maxiter=maxiter)
        self.K = K

    def _model(self, y, S, exog=None):
        return SARIMAX(y, exog=exog, order=self.order, concentrate_scale=True)

    def _exog(self, M: SeriesMatrix, day_idx: np.ndarray):
        S = M.n_slots
        s = np.tile(np.arange(S), len(day_idx))
        ang = 2 * np.pi * s[:, None] * np.arange(1, self.K + 1)[None, :] / S
        dow = np.repeat(M.dow[day_idx], S)
        dummies = np.stack([(dow == k).astype(float) for k in range(1, 5)], axis=1)
        return np.column_stack([np.ones(len(s)), np.sin(ang), np.cos(ang), dummies])  # constante como regresor
