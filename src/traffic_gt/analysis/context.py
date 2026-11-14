"""Contexto del estudio (F1, tarea 2; promesa P16): calendario y lluvia horaria.

Calendario (`context/calendario.csv`, un día hábil por fila, 4-nov → 4-dic):
  dow                    0 = lunes … 4 = viernes
  dia_pago               15 y último día hábil del mes; si el 15 cae en fin de semana, el viernes anterior.
  black_friday           27-nov-2026 (día de corte).
  feriado                feriado nacional de Guatemala (`holidays`); en el periodo no hay ninguno.
  vacaciones_escolares   1 en todo el periodo: el ciclo MINEDUC 2026 ya terminó.
  feriado y vacaciones_escolares son constantes: se documentan, no se modelan (plan, sección 1).

Lluvia (`context/lluvia_horaria.parquet`): Open-Meteo, un punto por corredor (centroide de los
puntos de apoyo de sus dos sentidos; celda de grilla más cercana, `cell_selection=nearest`, porque
la opción por defecto elige celdas con elevación parecida hasta ~7 km lejos), precipitación horaria en mm.
  precip_mm       Historical Forecast API (sin rezago de días; fuente principal).
  precip_era5_mm  Archive API con `models=era5` (contraste). Sin fijar el modelo, el archivo rellena
                  los días recientes con el mismo pronóstico y la "comparación" daría correlación 1.
                  ERA5 llega con ~5 días de rezago: NaN mientras tanto.
Open-Meteo reporta en la hora H la lluvia acumulada en la hora anterior (H−1 → H). Por eso, para una
franja t, la lluvia "observada hasta t" es la de la última hora H ≤ t (`rain_at_slots`).
"""

from __future__ import annotations

import json
from pathlib import Path

import holidays
import httpx
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
CORRIDORS = ROOT / "config/corridors.json"
CAL_OUT = ROOT / "context/calendario.csv"
RAIN_OUT = ROOT / "context/lluvia_horaria.parquet"

TZ = "America/Guatemala"
PERIOD = ("2026-11-04", "2026-12-04")
BLACK_FRIDAY = pd.Timestamp("2026-11-27")

FORECAST_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


# --- Calendario -------------------------------------------------------------------------------


def pay_days(start, end) -> set[pd.Timestamp]:
    """Días de pago: el 15 y el último día hábil de cada mes (fin de semana -> viernes anterior)."""
    out = set()
    for m in pd.period_range(pd.Timestamp(start).to_period("M"), pd.Timestamp(end).to_period("M")):
        for d in (pd.Timestamp(m.year, m.month, 15), m.end_time.normalize()):
            while d.day_of_week >= 5:
                d -= pd.Timedelta(days=1)
            out.add(d)
    return out


def build_calendar(start: str = PERIOD[0], end: str = PERIOD[1]) -> pd.DataFrame:
    days = pd.bdate_range(start, end)
    fer = holidays.country_holidays("GT", years=sorted({d.year for d in days}))
    pagos = pay_days(start, end)
    return pd.DataFrame(
        {
            "fecha": days.strftime("%Y-%m-%d"),
            "dow": days.day_of_week,
            "dia_pago": [int(d in pagos) for d in days],
            "black_friday": (days == BLACK_FRIDAY).astype(int),
            "feriado": [int(d.date() in fer) for d in days],
            "vacaciones_escolares": 1,
        }
    )


# --- Lluvia -----------------------------------------------------------------------------------


def corridor_points() -> pd.DataFrame:
    """Centroide de cada corredor (promedio de los puntos de apoyo de ambos sentidos)."""
    routes = json.loads(CORRIDORS.read_text())["routes"]
    rows = []
    for r in routes:
        pts = r.get("supporting_points") or [r["origin"][:2], *[v[:2] for v in r["via"]], r["destination"][:2]]
        rows += [{"corridor_id": r["corridor_id"], "lat": p[0], "lon": p[1]} for p in pts]
    return pd.DataFrame(rows).groupby("corridor_id", as_index=False)[["lat", "lon"]].mean().round(5)


def _fetch(url: str, lat: float, lon: float, start: str, end: str, client: httpx.Client, **extra) -> pd.DataFrame:
    params = {
        "cell_selection": "nearest",
        "latitude": lat,
        "longitude": lon,
        "hourly": "precipitation",
        "start_date": start,
        "end_date": end,
        "timezone": TZ,
        **extra,
    }
    r = client.get(url, params=params, timeout=180)
    r.raise_for_status()
    j = r.json()
    h = j["hourly"]
    return pd.DataFrame(
        {
            "hour_local": pd.to_datetime(h["time"]).tz_localize(TZ),
            "precip": h["precipitation"],
            "grid_lat": j["latitude"],
            "grid_lon": j["longitude"],
        }
    )


def build_rain(start: str, end: str) -> pd.DataFrame:
    """Lluvia horaria por corredor entre start y end (inclusive)."""
    pts = corridor_points()
    out = []
    with httpx.Client() as c:
        for _, p in pts.iterrows():
            f = _fetch(FORECAST_URL, p["lat"], p["lon"], start, end, c).rename(columns={"precip": "precip_mm"})
            try:
                a = _fetch(ARCHIVE_URL, p["lat"], p["lon"], start, end, c, models="era5")[["hour_local", "precip"]]
            except (httpx.HTTPStatusError, httpx.TimeoutException):  # ERA5 lento o sin cubrir fechas recientes
                a = pd.DataFrame(columns=["hour_local", "precip"])
            f = f.merge(a.rename(columns={"precip": "precip_era5_mm"}), on="hour_local", how="left")
            f.insert(0, "corridor_id", p["corridor_id"])
            f["lat"], f["lon"] = p["lat"], p["lon"]
            out.append(f)
    df = pd.concat(out, ignore_index=True)
    df["precip_era5_mm"] = df["precip_era5_mm"].astype(float)
    return df[["corridor_id", "hour_local", "precip_mm", "precip_era5_mm", "lat", "lon", "grid_lat", "grid_lon"]]


def rain_at_slots(panel: pd.DataFrame, rain: pd.DataFrame, col: str = "precip_mm") -> pd.Series:
    """Lluvia de la última hora completa ≤ t para cada fila del panel (sin mirar el futuro)."""
    left = panel[["corridor_id", "slot_local"]].reset_index().sort_values("slot_local")
    right = rain[["corridor_id", "hour_local", col]].dropna(subset=[col]).sort_values("hour_local")
    m = pd.merge_asof(
        left, right, left_on="slot_local", right_on="hour_local", by="corridor_id", direction="backward",
        tolerance=pd.Timedelta("1h"),  # sin dato de la última hora → NaN (no arrastrar lluvia de días anteriores)
    )
    return m.set_index("index")[col].reindex(panel.index).rename(f"rain_{col}")


def rain_summary(rain: pd.DataFrame, start="05:00", end="21:00") -> pd.DataFrame:
    """Por corredor: horas en la ventana de recolección, horas con lluvia > 0.1 mm y total (mm)."""
    r = rain[rain["hour_local"].dt.weekday < 5].set_index("hour_local").between_time(start, end).reset_index()
    g = r.groupby("corridor_id")
    return pd.DataFrame(
        {
            "horas": g.size(),
            "horas_lluvia": g["precip_mm"].apply(lambda s: int((s > 0.1).sum())),
            "total_mm": g["precip_mm"].sum().round(1),
            "max_mm_h": g["precip_mm"].max(),
            "corr_era5": g.apply(lambda x: x["precip_mm"].corr(x["precip_era5_mm"]), include_groups=False).round(2),
        }
    ).replace({np.nan: None})
