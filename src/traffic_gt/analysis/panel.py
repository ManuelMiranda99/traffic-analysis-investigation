"""Esquema común del panel (Guatemala, Bogotá y PEMS-BAY).

Una fila = una ruta (corredor × sentido) en una franja de un día hábil. La malla es completa:
si no hay dato, la fila existe con `duration_s` = NaN. Así el mismo código de modelos y
validación corre igual con los tres datasets; solo cambian `freq_min` y el número de franjas.

| columna            | tipo                  | nota                                                      |
|--------------------|-----------------------|-----------------------------------------------------------|
| dataset            | str                   | guatemala | bogota | pems_bay                              |
| route_id           | str                   | corredor_sentido                                          |
| corridor_id        | str                   |                                                           |
| direction          | str                   | entrada/salida (GT), A/B (Bogotá), N/S (PEMS-BAY)         |
| slot_local         | datetime con zona     | inicio de la franja, hora local de la ciudad              |
| date               | datetime64 (medianoche) | día local                                               |
| dow                | int                   | 0 = lunes … 4 = viernes                                   |
| slot_idx           | int                   | 0 … n_franjas−1 dentro del día                            |
| freq_min           | int                   | 10 (GT, PEMS-BAY) o 15 (Bogotá)                           |
| duration_s         | float                 | tiempo de viaje con tráfico                               |
| static_duration_s  | float                 | flujo libre                                               |
| distance_m         | float                 |                                                           |
| delay_s            | float                 | duration_s − static_duration_s (D1)                       |
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd

PANEL_COLUMNS = [
    "dataset",
    "route_id",
    "corridor_id",
    "direction",
    "slot_local",
    "date",
    "dow",
    "slot_idx",
    "freq_min",
    "duration_s",
    "static_duration_s",
    "distance_m",
    "delay_s",
]

# Ventana de recolección de Guatemala, reutilizada para los datasets de práctica.
DAY_START = "05:00"
DAY_END = "20:50"  # última franja (inclusive) cuando freq = 10 min


def slots_per_day(freq_min: int, start: str = DAY_START, end_hour: int = 21) -> int:
    h, m = map(int, start.split(":"))
    return (end_hour * 60 - (h * 60 + m)) // freq_min


def slot_grid(days: Iterable, freq_min: int, tz: str, start: str = DAY_START) -> pd.DataFrame:
    """Malla de franjas para los días dados: columnas slot_local, date, dow, slot_idx."""
    n = slots_per_day(freq_min, start)
    days = sorted(pd.Timestamp(d).normalize() for d in days)
    offs = pd.to_timedelta(start + ":00") + pd.to_timedelta(np.arange(n) * freq_min, unit="min")
    slots = pd.DatetimeIndex([d + o for d in days for o in offs]).tz_localize(tz)
    return pd.DataFrame(
        {
            "slot_local": slots,
            "date": slots.tz_localize(None).normalize(),
            "dow": slots.day_of_week,
            "slot_idx": np.tile(np.arange(n), len(days)),
        }
    )


def weekdays(start, end, exclude: Iterable = ()) -> list[pd.Timestamp]:
    """Días hábiles (lun-vie) entre start y end, inclusive, sin las fechas en `exclude`."""
    excl = {pd.Timestamp(d).normalize() for d in exclude}
    return [d for d in pd.bdate_range(start, end) if d not in excl]


def validate_panel(df: pd.DataFrame) -> None:
    """Comprueba el esquema y la malla. Lanza AssertionError con un mensaje claro."""
    missing = [c for c in PANEL_COLUMNS if c not in df.columns]
    assert not missing, f"faltan columnas: {missing}"
    assert df["dataset"].nunique() == 1, "un panel = un dataset"
    assert df["freq_min"].nunique() == 1, "freq_min debe ser única"
    assert isinstance(df["slot_local"].dtype, pd.DatetimeTZDtype), "slot_local debe tener zona horaria"
    dup = df.duplicated(["route_id", "slot_local"]).sum()
    assert dup == 0, f"{dup} filas duplicadas (route_id, slot_local)"
    assert df["dow"].between(0, 4).all(), "hay fines de semana"
    n = slots_per_day(int(df["freq_min"].iloc[0]))
    assert df["slot_idx"].between(0, n - 1).all(), "slot_idx fuera de rango"
    per = df.groupby(["route_id", "date"]).size()
    assert (per == n).all(), "malla incompleta: cada ruta × día debe tener todas sus franjas"
    d = (df["duration_s"] - df["static_duration_s"]) - df["delay_s"]
    assert (d.abs().fillna(0) < 1e-6).all(), "delay_s != duration_s - static_duration_s"


def summary(df: pd.DataFrame) -> pd.DataFrame:
    """Resumen por ruta: km, flujo libre, completitud y retraso (min)."""
    g = df.groupby("route_id")
    return pd.DataFrame(
        {
            "km": g["distance_m"].median() / 1000,
            "flujo_libre_min": g["static_duration_s"].median() / 60,
            "completitud": g["duration_s"].apply(lambda s: s.notna().mean()),
            "retraso_p50_min": g["delay_s"].median() / 60,
            "retraso_p90_min": g["delay_s"].quantile(0.9) / 60,
            "retraso_neg": g["delay_s"].apply(lambda s: (s < 0).mean()),
        }
    ).round(3)
