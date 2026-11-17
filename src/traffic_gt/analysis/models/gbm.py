"""LightGBM global, directo por horizonte (plan 4.5; promesa P6).

Un modelo por horizonte para todas las rutas (`route` categórica). Objetivo: y(t+h) o, con
`target="residual"`, y(t+h) − HA(franja objetivo) (variante a decidir en el fold 1). El número de
árboles se fija con early stopping usando el último día de entrenamiento como validación y luego se
reentrena con todo el entrenamiento.
"""

from __future__ import annotations

import lightgbm as lgb
import numpy as np

from traffic_gt.analysis.features import design, origin_features
from traffic_gt.analysis.models.base import Model
from traffic_gt.analysis.splits import Fold, SeriesMatrix, targets

DEFAULT_PARAMS = {
    "objective": "l2",
    "learning_rate": 0.05,
    "num_leaves": 15,
    "min_data_in_leaf": 60,
    "feature_fraction": 0.8,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "lambda_l2": 1.0,
    "verbose": -1,
    "seed": 0,
    "num_threads": 4,
}


def _rows(Xs: np.ndarray, ys: np.ndarray):
    """Aplana (R, D, S, F) -> filas con objetivo observado."""
    Xs, ys = Xs.reshape(-1, Xs.shape[-1]), ys.ravel()
    ok = ~np.isnan(ys)
    return Xs[ok], ys[ok]


class GBM(Model):
    name = "gbm"

    def __init__(self, params: dict | None = None, target: str = "level", max_rounds: int = 2000,
                 use_events: bool = True):
        self.params = {**DEFAULT_PARAMS, **(params or {})}
        self.target = target
        self.max_rounds = max_rounds
        self.use_events = use_events  # D-18: LightGBM se reporta con y sin `evento_programado`
        if not use_events:
            self.name = "gbm_sin_eventos"
        self._info = {}

    def _xy(self, M, fold, h, days, orig):
        names, X = design(M, fold, h, orig, exclude=() if self.use_events else ("evento_prog_t",))
        y = targets(M.Y, h, M.freq_min)
        X, y = X[:, days], y[:, days]
        base = X[..., names.index("ha_dow_hour_t")] if self.target == "residual" else 0
        return names, X, y - base, base

    def fit(self, M: SeriesMatrix, fold: Fold):
        self.fold_, self.models_ = fold, {}
        return self

    def predict(self, M: SeriesMatrix, fold: Fold, horizons: list[int]):
        orig = origin_features(M)
        out = {}
        for h in horizons:
            names, X, y, _ = self._xy(M, fold, h, fold.train, orig)
            F = X.shape[-1]
            last = X.shape[1] - 1  # último día de entrenamiento = validación
            Xa, ya = _rows(X[:, :last], y[:, :last])
            Xv, yv = _rows(X[:, last:], y[:, last:])
            cat = [names.index("route")]
            dtr = lgb.Dataset(Xa, ya, feature_name=names, categorical_feature=cat, free_raw_data=False)
            dva = lgb.Dataset(Xv, yv, reference=dtr)
            b = lgb.train(self.params, dtr, self.max_rounds, valid_sets=[dva],
                          callbacks=[lgb.early_stopping(100, verbose=False)])
            n_best = max(b.best_iteration, 50)
            Xall, yall = _rows(X, y)
            model = lgb.train(self.params, lgb.Dataset(Xall, yall, feature_name=names, categorical_feature=cat),
                              n_best)
            names, Xt, _, base_t = self._xy(M, fold, h, fold.test, orig)
            pred = model.predict(Xt.reshape(-1, F)).reshape(Xt.shape[:3]) + base_t
            out[h] = pred
            self.models_[h] = model
            imp = model.feature_importance("gain")
            top = np.argsort(imp)[::-1][:8]
            self._info[f"h{h}"] = {"n_arboles": n_best, "n_train": len(yall),
                                   "top_gain": [names[i] for i in top]}
        return out

    def info(self):
        return {"target": self.target, "use_events": self.use_events, **self._info}
