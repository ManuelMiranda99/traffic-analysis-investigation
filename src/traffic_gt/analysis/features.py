"""Variables para LightGBM (plan 4.5). Todas usan información ≤ t (origen), salvo el perfil HA,
que se calcula solo con los días de entrenamiento (excluyendo el propio día en las filas de entrenamiento). Prueba: tests/test_splits_no_leakage.py.

Cada variable es un array (rutas, días, franjas) indexado por el ORIGEN o; las de "franja objetivo"
dependen del horizonte h.
"""

from __future__ import annotations

import warnings

import numpy as np

from traffic_gt.analysis.models.baseline import START_MIN
from traffic_gt.analysis.splits import Fold, SeriesMatrix, combine_steps, horizon_steps, shift_slots

N_LAGS = 6
EVENT_FEATURE = "evento_programado"  # columna de M.exog (solo Guatemala)


def _nan(f, *a, **k):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return f(*a, **k)


def prev_same_dow(dow: np.ndarray) -> np.ndarray:
    """Índice del día hábil anterior con el mismo día de la semana (−1 si no hay)."""
    out = np.full(len(dow), -1)
    last = {}
    for i, dw in enumerate(dow):
        out[i] = last.get(dw, -1)
        last[dw] = i
    return out


def _take_days(Y: np.ndarray, idx: np.ndarray) -> np.ndarray:
    out = np.full_like(Y, np.nan)
    ok = idx >= 0
    out[:, ok] = Y[:, idx[ok]]
    return out


def origin_features(M: SeriesMatrix) -> dict[str, np.ndarray]:
    """Variables que no dependen del horizonte (solo pasado del día y días previos)."""
    Y = M.Y
    R, D, S = Y.shape
    f = {f"lag{k}": shift_slots(Y, -k) for k in range(N_LAGS + 1)}
    f["diff1"] = f["lag0"] - f["lag1"]
    f["diff3"] = f["lag0"] - f["lag3"]
    for w in (3, 6):
        stack = np.stack([f[f"lag{k}"] for k in range(w)])
        f[f"rmean{w}"] = _nan(np.nanmean, stack, axis=0)
        f[f"rstd{w}"] = _nan(np.nanstd, stack, axis=0)
    f["prev_day_origin"] = _take_days(Y, np.arange(D) - 1)
    f["origin_slot"] = np.broadcast_to(np.arange(S), Y.shape).astype(float)
    f["first_slot"] = (f["origin_slot"] == 0).astype(float)
    f["dow"] = np.broadcast_to(M.dow[None, :, None], Y.shape).astype(float)
    f["route"] = np.broadcast_to(np.arange(R)[:, None, None], Y.shape).astype(float)
    # Información espacial en t: sentido opuesto y media de las otras rutas
    opp = np.full(R, -1)
    for i in range(R):
        j = [k for k in range(R) if k != i and M.corridor[k] == M.corridor[i]]
        opp[i] = j[0] if j else -1
    lag0 = f["lag0"]
    f["opp_lag0"] = np.where((opp >= 0)[:, None, None], lag0[np.maximum(opp, 0)], np.nan)
    tot, cnt = np.nansum(lag0, axis=0), (~np.isnan(lag0)).sum(axis=0)
    own = np.nan_to_num(lag0)
    f["others_mean_lag0"] = _nan(np.divide, tot[None] - own, cnt[None] - (~np.isnan(lag0)))
    return f


def ha_feature(Y: np.ndarray, dow: np.ndarray, train_idx: np.ndarray, groups: np.ndarray,
               use_dow: bool) -> np.ndarray:
    """Perfil HA (R, D, S) calculado con el entrenamiento. En los días de entrenamiento se excluye el
    propio día (leave-one-day-out): si no, la variable contiene al objetivo y el modelo aprende a
    confiar en ella más de lo que merece fuera de la muestra."""
    R, D, _ = Y.shape
    gs = np.unique(groups, return_inverse=True)[1]
    G = gs.max() + 1
    onehot = np.eye(G)[gs]  # (S, G)
    obs = ~np.isnan(Y)
    daysum = np.nan_to_num(Y) @ onehot  # (R, D, G)
    daycnt = obs.astype(float) @ onehot
    key = dow if use_dow else np.zeros(D, dtype=int)
    in_train = np.zeros(D, bool)
    in_train[train_idx] = True
    tot_s = np.zeros((R, 5, G))
    tot_c = np.zeros((R, 5, G))
    for d in train_idx:
        tot_s[:, key[d]] += daysum[:, d]
        tot_c[:, key[d]] += daycnt[:, d]
    s = tot_s[:, key] - np.where(in_train[None, :, None], daysum, 0)
    c = tot_c[:, key] - np.where(in_train[None, :, None], daycnt, 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        val = np.where(c > 0, s / c, np.nan)
    return val[:, :, gs]  # (R, D, S)


def target_features(M: SeriesMatrix, train_idx: np.ndarray, h_min: int) -> dict[str, np.ndarray]:
    """Variables de la franja objetivo o + h: perfiles HA (solo entrenamiento) y días previos."""
    Y = M.Y
    lo, hi = horizon_steps(h_min, M.freq_min)
    S = M.n_slots
    hours = (START_MIN + np.arange(S) * M.freq_min) // 60
    prof = {
        "ha_dow_hour_t": ha_feature(Y, M.dow, train_idx, hours, use_dow=True),
        "ha_dow_slot_t": ha_feature(Y, M.dow, train_idx, np.arange(S), use_dow=True),
        "ha_pool_t": ha_feature(Y, M.dow, train_idx, np.arange(S), use_dow=False),
        "prev_day_t": _take_days(Y, np.arange(Y.shape[1]) - 1),
        "prev_week_t": _take_days(Y, prev_same_dow(M.dow)),
    }
    # D-18: los eventos programados (obras, eventos masivos anunciados) se conocen antes del pronóstico,
    # así que se puede usar su valor en la franja objetivo. Los imprevistos nunca entran como variable.
    if EVENT_FEATURE in M.exog:
        prof["evento_prog_t"] = np.nan_to_num(M.exog[EVENT_FEATURE])
    out = {k: combine_steps({lo: shift_slots(v, lo), hi: shift_slots(v, hi)}, h_min, M.freq_min)
           for k, v in prof.items()}
    out["target_min"] = START_MIN + np.broadcast_to(np.arange(S), Y.shape) * M.freq_min + h_min
    return out


def design(M: SeriesMatrix, fold: Fold, h_min: int, orig: dict | None = None, exclude: tuple[str, ...] = ()):
    """Devuelve (nombres, X (R, D, S, F)) con todas las variables para el horizonte h, menos `exclude`."""
    orig = orig if orig is not None else origin_features(M)
    feats = {k: v for k, v in {**orig, **target_features(M, fold.train, h_min)}.items() if k not in exclude}
    names = list(feats)
    return names, np.stack([np.asarray(feats[n], dtype=float) for n in names], axis=-1)
