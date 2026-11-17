"""Métricas de pronóstico (plan 4.7; promesas P8, P9, P17).

MAE y RMSE en minutos por modelo × horizonte, y desagregados por corredor × sentido, periodo y día.
Skill frente al HA = 1 − MAE_modelo / MAE_HA. Intervalos del 95 % por bootstrap por bloques de día:
cuantifican la incertidumbre de la métrica; no son un contraste de hipótesis (A3).
Todos los modelos se evalúan sobre las mismas filas (objetivo observado y pronóstico disponible).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from traffic_gt.analysis.splits import Fold, SeriesMatrix, targets

START_MIN = 5 * 60

# Congelados el 13-nov (D-21); deben coincidir con model_dataset.PERIODOS.
PERIODS = [
    ("pico_am", 6 * 60, 11 * 60),
    ("valle", 11 * 60, 16 * 60),
    ("pico_pm", 16 * 60, 19 * 60),
]
DOW_NAMES = ["lun", "mar", "mie", "jue", "vie"]
# Columnas de M.exog usadas solo para evaluar (D-18), nunca como variables de los modelos.
EVENT_FLAG = "evento_atipico"
REVIEWED_FLAG = "bitacora_revisada"


def period_of(minute_of_day: np.ndarray) -> np.ndarray:
    out = np.full(len(minute_of_day), "resto", dtype=object)
    for name, a, b in PERIODS:
        out[(minute_of_day >= a) & (minute_of_day < b)] = name
    return out


def forecast_table(
    M: SeriesMatrix, fold: Fold, preds: dict[str, dict[int, np.ndarray]], horizons: list[int]
) -> pd.DataFrame:
    """Tabla larga: una fila por modelo × horizonte × ruta × día × origen, con y_true y y_pred (s)."""
    R, Dt, S = len(M.routes), len(fold.test), M.n_slots
    r, d, o = (a.ravel() for a in np.meshgrid(np.arange(R), np.arange(Dt), np.arange(S), indexing="ij"))
    frames = []
    for h in horizons:
        y = targets(M.Y[:, fold.test], h, M.freq_min).ravel()
        flags = {}
        if EVENT_FLAG in M.exog:  # D-18: bandera de evento (programado o imprevisto) en la franja objetivo
            ev = np.nan_to_num(M.exog[EVENT_FLAG][:, fold.test])
            flags["con_evento"] = targets(ev, h, M.freq_min).ravel() > 0
        if REVIEWED_FLAG in M.exog:  # sin bitácora revisada, con_evento = False no significa "sin evento"
            flags["bitacora_revisada"] = np.nan_to_num(M.exog[REVIEWED_FLAG][:, fold.test]).ravel() > 0
        cols = {m: p[h].ravel() for m, p in preds.items()}
        ok = ~np.isnan(y)
        for v in cols.values():
            ok &= ~np.isnan(v)
        base = pd.DataFrame(
            {
                "fold": fold.name,
                "horizon_min": h,
                "route_id": np.asarray(M.routes, dtype=object)[r[ok]],
                "corridor_id": np.asarray(M.corridor, dtype=object)[r[ok]],
                "direction": np.asarray(M.direction, dtype=object)[r[ok]],
                "date": M.days[fold.test][d[ok]],
                "origin_slot": o[ok],
                "y_true": y[ok],
            }
        )
        tmin = START_MIN + base["origin_slot"].to_numpy() * M.freq_min + h
        base["target_min"] = tmin
        base["period"] = period_of(tmin)
        base["dow"] = np.asarray(DOW_NAMES, dtype=object)[base["date"].dt.day_of_week.to_numpy()]
        for k, v in flags.items():
            base[k] = v[ok]
        for m, v in cols.items():
            frames.append(base.assign(model=m, y_pred=v[ok]))
    df = pd.concat(frames, ignore_index=True)
    df["err"] = df["y_pred"] - df["y_true"]
    return df


def metrics(df: pd.DataFrame, by: list[str] | None = None) -> pd.DataFrame:
    """MAE, RMSE y retraso medio en minutos; n filas."""
    by = ["model", "horizon_min"] + (by or [])
    g = df.assign(ae=df["err"].abs() / 60, se=(df["err"] / 60) ** 2, y=df["y_true"] / 60).groupby(by)
    out = pd.DataFrame(
        {"mae_min": g["ae"].mean(), "rmse_min": np.sqrt(g["se"].mean()), "retraso_medio_min": g["y"].mean(),
         "n": g.size()}
    )
    out["mae_rel"] = out["mae_min"] / out["retraso_medio_min"].abs()
    return out.reset_index()


def add_skill(m: pd.DataFrame, ref: str = "ha") -> pd.DataFrame:
    """skill = 1 − MAE / MAE_ref en la misma celda (horizonte y desagregación)."""
    keys = [c for c in m.columns if c not in {"model", "mae_min", "rmse_min", "retraso_medio_min", "n", "mae_rel"}]
    r = m[m["model"] == ref].set_index(keys)["mae_min"].rename("mae_ref")
    out = m.join(r, on=keys)
    out[f"skill_vs_{ref}"] = 1 - out["mae_min"] / out["mae_ref"]
    return out.drop(columns="mae_ref")


def bootstrap_ci(df: pd.DataFrame, by: list[str] | None = None, n_boot: int = 1000, seed: int = 0,
                 ref: str | None = "ha") -> pd.DataFrame:
    """IC 95 % de MAE, RMSE (y skill vs ref) remuestreando días completos (bloques de día)."""
    by = ["model", "horizon_min"] + (by or [])
    rng = np.random.default_rng(seed)
    d = df.assign(ae=df["err"].abs() / 60, se=(df["err"] / 60) ** 2)
    day = d.groupby(by + ["date"]).agg(ae=("ae", "sum"), se=("se", "sum"), n=("ae", "size"))
    days = d["date"].drop_duplicates().sort_values().to_numpy()
    W = np.stack([np.bincount(rng.integers(0, len(days), len(days)), minlength=len(days))
                  for _ in range(n_boot)])  # (B, n_días): veces que entra cada día
    rows = []
    cells = day.reset_index()
    cells["di"] = np.searchsorted(days, cells["date"].to_numpy())
    mae_by_cell = {}
    for key, g in cells.groupby(by):
        w = W[:, g["di"].to_numpy()]
        n = w @ g["n"].to_numpy()
        mae = (w @ g["ae"].to_numpy()) / n
        rmse = np.sqrt((w @ g["se"].to_numpy()) / n)
        mae_by_cell[key] = mae
        rows.append((*key, *np.nanpercentile(mae, [2.5, 97.5]), *np.nanpercentile(rmse, [2.5, 97.5])))
    out = pd.DataFrame(rows, columns=by + ["mae_lo", "mae_hi", "rmse_lo", "rmse_hi"])
    if ref is not None:
        sk = []
        for key, mae in mae_by_cell.items():
            rkey = (ref, *key[1:])
            sk.append(np.nanpercentile(1 - mae / mae_by_cell[rkey], [2.5, 97.5]) if rkey in mae_by_cell
                      else (np.nan, np.nan))
        out[["skill_lo", "skill_hi"]] = np.array(sk)
    return out


def summary_table(df: pd.DataFrame, by: list[str] | None = None, n_boot: int = 1000, ref: str = "ha") -> pd.DataFrame:
    """Métricas + skill + IC bootstrap en una sola tabla."""
    m = add_skill(metrics(df, by), ref) if ref in set(df["model"]) else metrics(df, by)
    ci = bootstrap_ci(df, by, n_boot=n_boot, ref=ref if ref in set(df["model"]) else None)
    keys = ["model", "horizon_min"] + (by or [])
    return m.merge(ci, on=keys).round(4)
