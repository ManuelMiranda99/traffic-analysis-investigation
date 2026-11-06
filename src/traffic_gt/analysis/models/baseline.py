"""Línea base y referencias (plan 4.2; promesa P4).

- HA-principal: media por ruta × día de la semana × hora (lo prometido en A3).
- HA-franja: ruta × día de la semana × franja.  HA-pool: ruta × franja (todos los días juntos).
- Persistencia: y(t+h) = último valor observado del día hasta t.
- Naive estacional: misma franja del día hábil anterior.
El HA no depende del horizonte ni de lo observado en el día de prueba. Los huecos de cada
perfil se rellenan con el nivel más agregado (ruta × franja y luego ruta).
"""

from __future__ import annotations

import warnings

import numpy as np

from traffic_gt.analysis.models.base import StepModel
from traffic_gt.analysis.splits import Fold, SeriesMatrix, shift_slots

START_MIN = 5 * 60  # 05:00


def _nanmean(a: np.ndarray, axis) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(a, axis=axis)


def pool_profile(Ytr: np.ndarray) -> np.ndarray:
    """(R, S): media ruta × franja, con relleno por la media de la ruta."""
    p = _nanmean(Ytr, axis=1)
    route_mean = _nanmean(Ytr.reshape(len(Ytr), -1), axis=1)[:, None]
    return np.where(np.isnan(p), route_mean, p)


def dow_profile(Ytr: np.ndarray, dow_tr: np.ndarray, group_of_slot: np.ndarray) -> np.ndarray:
    """(R, 5, S): media ruta × dow × grupo de franjas (la franja misma o su hora), con relleno pool."""
    R, _, S = Ytr.shape
    pool = pool_profile(Ytr)
    out = np.full((R, 5, S), np.nan)
    for dw in range(5):
        Yd = Ytr[:, dow_tr == dw, :]
        if Yd.shape[1] == 0:
            continue
        for g in np.unique(group_of_slot):
            cols = group_of_slot == g
            out[:, dw, cols] = _nanmean(Yd[:, :, cols].reshape(R, -1), axis=1)[:, None]
    return np.where(np.isnan(out), pool[:, None, :], out)


class _HA(StepModel):
    by_hour = True
    use_dow = True

    def fit(self, M: SeriesMatrix, fold: Fold):
        Ytr = M.Y[:, fold.train]
        S = M.n_slots
        if self.use_dow:
            groups = (START_MIN + np.arange(S) * M.freq_min) // 60 if self.by_hour else np.arange(S)
            self.profile_ = dow_profile(Ytr, M.dow[fold.train], groups)  # (R, 5, S)
        else:
            self.profile_ = np.repeat(pool_profile(Ytr)[:, None, :], 5, axis=1)
        return self

    def predict_steps(self, M: SeriesMatrix, fold: Fold, max_step: int):
        base = self.profile_[:, M.dow[fold.test], :]  # (R, Dt, S): valor en la franja objetivo
        return {k: shift_slots(base, k) for k in range(1, max_step + 1)}


class HAPrincipal(_HA):
    name = "ha"


class HAFranja(_HA):
    name = "ha_franja"
    by_hour = False


class HAPool(_HA):
    name = "ha_pool"
    use_dow = False


class Persistence(StepModel):
    name = "persistencia"

    def fit(self, M, fold):
        self.pool_ = pool_profile(M.Y[:, fold.train])
        return self

    def predict_steps(self, M, fold, max_step):
        Yt = M.Y[:, fold.test]
        last = _ffill_slots(Yt)
        out = {}
        for k in range(1, max_step + 1):
            fb = shift_slots(np.broadcast_to(self.pool_[:, None, :], Yt.shape), k)
            out[k] = np.where(np.isnan(last), fb, last)
        return out


class SeasonalNaive(StepModel):
    name = "naive_estacional"

    def fit(self, M, fold):
        self.pool_ = pool_profile(M.Y[:, fold.train])
        return self

    def predict_steps(self, M, fold, max_step):
        prev = M.Y[:, fold.test - 1]  # día hábil anterior (siempre existe: train no vacío)
        prev = np.where(np.isnan(prev), self.pool_[:, None, :], prev)
        return {k: shift_slots(prev, k) for k in range(1, max_step + 1)}


def _ffill_slots(A: np.ndarray) -> np.ndarray:
    """Último valor observado hasta cada franja, dentro del mismo día."""
    n = A.shape[-1]
    idx = np.where(~np.isnan(A), np.arange(n), -1)
    idx = np.maximum.accumulate(idx, axis=-1)
    out = np.take_along_axis(A, np.maximum(idx, 0), axis=-1)
    return np.where(idx < 0, np.nan, out)
