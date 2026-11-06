"""Interfaz común de los modelos.

Contrato: `fit(M, fold)` solo puede mirar `M.Y[:, fold.train]`. `predict(M, fold, horizons)` devuelve
{h_min: array (rutas, días de prueba, franjas)} donde el valor en la franja o es el pronóstico hecho en
el origen o (con información ≤ o) para o + h. Los días de prueba se pueden usar hasta el origen.
"""

from __future__ import annotations

import numpy as np

from traffic_gt.analysis.splits import Fold, SeriesMatrix, combine_steps, horizon_steps


class Model:
    name = "model"

    def fit(self, M: SeriesMatrix, fold: Fold) -> Model:
        return self

    def predict(self, M: SeriesMatrix, fold: Fold, horizons: list[int]) -> dict[int, np.ndarray]:
        raise NotImplementedError

    def info(self) -> dict:
        """Metadatos para el registro (tiempo de ajuste, parámetros elegidos, etc.)."""
        return {}


class StepModel(Model):
    """Modelo que pronostica por pasos (1, 2, … k franjas adelante); los horizontes se derivan."""

    def predict_steps(self, M: SeriesMatrix, fold: Fold, max_step: int) -> dict[int, np.ndarray]:
        raise NotImplementedError

    def predict(self, M: SeriesMatrix, fold: Fold, horizons: list[int]) -> dict[int, np.ndarray]:
        max_step = max(horizon_steps(h, M.freq_min)[1] for h in horizons)
        steps = self.predict_steps(M, fold, max_step)
        return {h: combine_steps(steps, h, M.freq_min) for h in horizons}
