"""Backtest cronológico de los modelos de retraso (F2; promesas P4–P9).

Ejemplos:
  uv run python scripts/run_backtest.py --dataset bogota
  uv run python scripts/run_backtest.py --dataset pems_bay --fold 1 2 --models ha persistencia sarima gbm
  uv run python scripts/run_backtest.py --dataset bogota --train-weeks 1      # curva de aprendizaje
  uv run python scripts/run_backtest.py --dataset guatemala --fold 1          # F3 (formativo)
  uv run python scripts/run_backtest.py --dataset guatemala --smoke          # prueba con el último día

Salidas en data/backtests/<dataset>/<etiqueta>/: predictions.parquet, metrics.csv (modelo × horizonte),
metrics_route.csv, metrics_period.csv y run_info.json (tiempos de ajuste, parámetros).
Los resultados de bogota y pems_bay solo van al Anexo B.
"""

from __future__ import annotations

import argparse
import json
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from traffic_gt.analysis.evaluate import forecast_table, metrics, summary_table
from traffic_gt.analysis.models import MODEL_NAMES, get_model
from traffic_gt.analysis.panel import validate_panel
from traffic_gt.analysis.splits import (
    DEFAULT_HORIZONS,
    Fold,
    SeriesMatrix,
    guatemala_folds,
    valid_horizons,
    weekly_folds,
)

ROOT = Path(__file__).resolve().parents[1]
PANELS = {
    "bogota": ROOT / "data/external/bogota/panel.parquet",
    "pems_bay": ROOT / "data/external/pems_bay/panel.parquet",
    "guatemala": ROOT / "data/processed/dataset_modelo.parquet",  # dataset único (D-19)
}
DEFAULT_MODELS = ["ha", "ha_franja", "ha_pool", "persistencia", "naive_estacional", "sarima", "gbm", "gbm_sin_eventos", "reg_lineal", "reg_lightgbm"]


def load(dataset: str) -> SeriesMatrix:
    p = pd.read_parquet(PANELS[dataset])
    if dataset == "guatemala" and "provider" in p.columns:
        p = p[p["provider"] == "google"]
    validate_panel(p)
    # Exógenas solo en Guatemala. evento_atipico y bitacora_revisada se usan solo para evaluar (D-18).
    return SeriesMatrix.from_panel(p, exog=["evento_programado", "dia_pago", "evento_atipico", "bitacora_revisada"])


def main() -> None:
    warnings.filterwarnings("ignore", module="statsmodels")  # la convergencia se registra en run_info.json
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=PANELS, required=True)
    ap.add_argument("--fold", type=int, nargs="*", help="folds a correr (1 = primero). Por defecto: 1 y 2")
    ap.add_argument("--models", nargs="*", default=DEFAULT_MODELS, choices=MODEL_NAMES)
    ap.add_argument("--horizons", type=int, nargs="*")
    ap.add_argument("--train-weeks", type=int, help="limitar el entrenamiento a las últimas N semanas")
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--tag", default="", help="sufijo para la carpeta de salida")
    ap.add_argument("--smoke", action="store_true",
                    help="prueba de punta a punta: entrena con todos los días menos el último y prueba con el último")
    a = ap.parse_args()

    M = load(a.dataset)
    horizons = valid_horizons(a.horizons or DEFAULT_HORIZONS[M.freq_min], M.freq_min)
    if a.smoke:
        n = len(M.days)
        folds = [Fold("smoke", np.arange(n - 1), np.array([n - 1]))]
        folds[0].check()
    elif a.dataset == "guatemala":
        folds = guatemala_folds(M.days)
    else:
        folds = weekly_folds(M.days, train_weeks=a.train_weeks)
    if not folds:
        raise SystemExit("No hay días de prueba para los folds pedidos (¿usar --smoke?)")
    if a.train_weeks and a.dataset != "guatemala":
        folds = [f for f in folds if len(f.train) >= 5 * a.train_weeks - 1]  # solo folds con N semanas completas
    wanted = a.fold or [1, 2]
    folds = [folds[i - 1] for i in wanted if i - 1 < len(folds)]

    label = "smoke" if a.smoke else (f"tw{a.train_weeks}" if a.train_weeks else "expanding")
    out = ROOT / "data/backtests" / a.dataset / (label + (f"_{a.tag}" if a.tag else ""))
    out.mkdir(parents=True, exist_ok=True)
    print(f"{a.dataset}: {len(M.routes)} rutas, {len(M.days)} días, {M.freq_min} min | horizontes {horizons}")

    tables, info = [], {}
    for fold in folds:
        d = M.days
        print(f"\n== {fold.name}: train {d[fold.train[0]]:%Y-%m-%d}..{d[fold.train[-1]]:%Y-%m-%d} "
              f"({len(fold.train)} días) | test {d[fold.test[0]]:%Y-%m-%d}..{d[fold.test[-1]]:%Y-%m-%d}")
        preds = {}
        for name in a.models:
            t0 = time.perf_counter()
            model = get_model(name).fit(M, fold)
            t1 = time.perf_counter()
            preds[name] = model.predict(M, fold, horizons)
            t2 = time.perf_counter()
            info[f"{fold.name}/{name}"] = {"fit_s": round(t1 - t0, 2), "predict_s": round(t2 - t1, 2), **model.info()}
            print(f"  {name:<17} ajuste {t1 - t0:7.1f} s | pronóstico {t2 - t1:6.1f} s")
        tables.append(forecast_table(M, fold, preds, horizons))

    df = pd.concat(tables, ignore_index=True)
    df.to_parquet(out / "predictions.parquet", index=False)
    main_tbl = summary_table(df, n_boot=a.n_boot)
    main_tbl.to_csv(out / "metrics.csv", index=False)
    metrics(df, ["route_id"]).to_csv(out / "metrics_route.csv", index=False)
    metrics(df, ["period"]).to_csv(out / "metrics_period.csv", index=False)
    metrics(df, ["fold"]).to_csv(out / "metrics_fold.csv", index=False)
    if "con_evento" in df.columns:  # D-18: métricas con y sin franjas con evento, solo días con bitácora revisada
        rev = df[df["bitacora_revisada"]] if "bitacora_revisada" in df.columns else df
        if len(rev):
            summary_table(rev, ["con_evento"], n_boot=a.n_boot).to_csv(out / "metrics_evento.csv", index=False)
    (out / "run_info.json").write_text(json.dumps(info, indent=2, default=str))

    pd.set_option("display.width", 200)
    piv = main_tbl.pivot(index="model", columns="horizon_min", values="mae_min").round(2)
    sk = main_tbl.pivot(index="model", columns="horizon_min", values="skill_vs_ha").round(3) \
        if "skill_vs_ha" in main_tbl else None
    print(f"\nMAE (min), {len(folds)} fold(s), {df.groupby('model').size().iloc[0]:,} pronósticos por modelo")
    print(piv.sort_values(piv.columns[0]).to_string())
    if sk is not None:
        print("\nSkill vs HA (1 − MAE/MAE_HA)")
        print(sk.loc[piv.sort_values(piv.columns[0]).index].to_string())
    print(f"\n-> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
