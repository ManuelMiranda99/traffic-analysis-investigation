"""Estructura temporal y validación cronológica (plan 4.1, 4.4 y 4.6; promesa P7).

- La serie es "laboral": los días hábiles se apilan como una matriz ruta × día × franja. Noches y
  fines de semana no existen, y ningún pronóstico cruza la noche: un origen t con horizonte h solo
  se evalúa si t + h cae en el mismo día.
- Folds semanales con ventana creciente (expanding window): se entrena con todos los días anteriores
  a la semana de prueba (o con las últimas `train_weeks` semanas, para la curva de aprendizaje).
- Horizontes en minutos. Si h no es múltiplo de la frecuencia (15 min con franjas de 10), el objetivo
  es la interpolación lineal entre los pasos vecinos (D-07): y(t+15) = [y(t+10) + y(t+20)] / 2.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

DEFAULT_HORIZONS = {10: [10, 15, 20, 30, 60], 15: [15, 30, 60]}

# Folds fijos de Guatemala (plan 4.6). Fechas de prueba inclusive.
GUATEMALA_FOLDS = {
    1: ("2026-11-16", "2026-11-20"),  # formativo
    2: ("2026-11-23", "2026-11-27"),  # sumativo principal
    3: ("2026-11-30", "2026-12-04"),  # sumativo adicional (opcional)
}


@dataclass
class SeriesMatrix:
    """Panel en forma de matriz. Y[r, d, s] = retraso (s) de la ruta r, día d, franja s."""

    Y: np.ndarray
    routes: list[str]
    days: pd.DatetimeIndex
    freq_min: int
    dataset: str
    corridor: list[str]
    direction: list[str]
    # Variables exógenas conocidas de antemano, mismas dimensiones que Y (p. ej. evento_programado, dia_pago).
    exog: dict[str, np.ndarray] = field(default_factory=dict)

    @property
    def n_slots(self) -> int:
        return self.Y.shape[2]

    @property
    def dow(self) -> np.ndarray:
        return self.days.day_of_week.to_numpy()

    @classmethod
    def from_panel(cls, panel: pd.DataFrame, value: str = "delay_s", exog: list[str] = ()) -> SeriesMatrix:
        routes = sorted(panel["route_id"].unique())
        days = pd.DatetimeIndex(sorted(panel["date"].unique()))
        n = int(panel["slot_idx"].max()) + 1
        r = pd.Categorical(panel["route_id"], categories=routes).codes
        d = days.get_indexer(pd.DatetimeIndex(panel["date"]))
        Y = np.full((len(routes), len(days), n), np.nan)
        s = panel["slot_idx"].to_numpy()
        Y[r, d, s] = panel[value].to_numpy(dtype=float)
        X = {}
        for c in exog:
            if c in panel.columns:
                X[c] = np.full_like(Y, np.nan)
                X[c][r, d, s] = panel[c].to_numpy(dtype=float)
        meta = panel.drop_duplicates("route_id").set_index("route_id").loc[routes]
        return cls(
            Y=Y,
            routes=routes,
            days=days,
            freq_min=int(panel["freq_min"].iloc[0]),
            dataset=str(panel["dataset"].iloc[0]),
            corridor=meta["corridor_id"].tolist(),
            direction=meta["direction"].tolist(),
            exog=X,
        )


@dataclass(frozen=True)
class Fold:
    name: str
    train: np.ndarray  # índices de días (en SeriesMatrix.days)
    test: np.ndarray

    def check(self) -> None:
        assert len(self.train) and len(self.test), f"{self.name}: train o test vacío"
        assert self.train.max() < self.test.min(), f"{self.name}: fuga temporal (train >= test)"


def weekly_folds(days: pd.DatetimeIndex, min_train_days: int = 5, train_weeks: int | None = None) -> list[Fold]:
    """Un fold por semana calendario de prueba, con todos los días previos como entrenamiento."""
    week = days.to_period("W-SUN")
    folds = []
    for w in week.unique():
        test = np.flatnonzero(week == w)
        train = np.arange(test.min())
        if train_weeks is not None:
            train = train[week[train] >= w - train_weeks]
        if len(train) >= min_train_days:
            f = Fold(f"fold{len(folds) + 1}", train, test)
            f.check()
            folds.append(f)
    return folds


def guatemala_folds(days: pd.DatetimeIndex) -> list[Fold]:
    folds = []
    for k, (a, b) in GUATEMALA_FOLDS.items():
        test = np.flatnonzero((days >= a) & (days <= b))
        if len(test):
            f = Fold(f"fold{k}", np.flatnonzero(days < a), test)
            f.check()
            folds.append(f)
    return folds


def horizon_steps(h_min: int, freq_min: int) -> tuple[int, int]:
    """Pasos (lo, hi) a combinar. Iguales si h es múltiplo de freq; si no, se interpola."""
    x = h_min / freq_min
    return math.floor(x), math.ceil(x)


def valid_horizons(horizons: list[int], freq_min: int) -> list[int]:
    return [h for h in horizons if horizon_steps(h, freq_min)[0] >= 1]


def combine_steps(step_values: dict[int, np.ndarray], h_min: int, freq_min: int) -> np.ndarray:
    """De pronósticos por paso {k: array} al pronóstico de h minutos (interpolando si hace falta)."""
    lo, hi = horizon_steps(h_min, freq_min)
    return step_values[lo] if lo == hi else (step_values[lo] + step_values[hi]) / 2


def shift_slots(A: np.ndarray, k: int) -> np.ndarray:
    """B[..., o] = A[..., o + k] (NaN si se sale del día). k > 0 mira al futuro, k < 0 al pasado."""
    B = np.full_like(A, np.nan)
    n = A.shape[-1]
    if k >= 0:
        B[..., : n - k] = A[..., k:]
    else:
        B[..., -k:] = A[..., : n + k]
    return B


def targets(Y: np.ndarray, h_min: int, freq_min: int) -> np.ndarray:
    """T[..., o] = objetivo a h minutos desde el origen o, dentro del mismo día (NaN si no existe)."""
    lo, hi = horizon_steps(h_min, freq_min)
    return combine_steps({lo: shift_slots(Y, lo), hi: shift_slots(Y, hi)}, h_min, freq_min)
