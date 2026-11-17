"""Modelos de pronóstico del retraso. Todos comparten la interfaz de `base.Model`."""

from traffic_gt.analysis.models.base import Model, StepModel

__all__ = ["MODEL_NAMES", "Model", "StepModel", "get_model"]

MODEL_NAMES = ["ha", "ha_franja", "ha_pool", "persistencia", "naive_estacional", "sarima", "sarima_fourier", "gbm", "gbm_sin_eventos", "reg_lineal", "reg_lightgbm"]


def get_model(name: str, **kw) -> Model:
    from traffic_gt.analysis.models import baseline

    simple = {
        "ha": baseline.HAPrincipal,
        "ha_franja": baseline.HAFranja,
        "ha_pool": baseline.HAPool,
        "persistencia": baseline.Persistence,
        "naive_estacional": baseline.SeasonalNaive,
    }
    if name in simple:
        return simple[name](**kw)
    if name == "sarima":
        from traffic_gt.analysis.models.sarima import Sarima

        return Sarima(**kw)
    if name == "sarima_fourier":
        from traffic_gt.analysis.models.sarima import SarimaFourier

        return SarimaFourier(**kw)
    if name in ("gbm", "gbm_sin_eventos"):
        from traffic_gt.analysis.models.gbm import GBM

        return GBM(**kw) if name == "gbm" else GBM(use_events=False, **kw)
    if name in ("reg_lineal", "reg_lightgbm"):
        from traffic_gt.analysis.models.regression import RegGBM, RegLinear

        return (RegLinear if name == "reg_lineal" else RegGBM)(**kw)
    raise ValueError(f"modelo desconocido: {name} (opciones: {MODEL_NAMES})")
