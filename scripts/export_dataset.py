"""Exporta el dataset único de modelado (D-19) a data/export/ como un solo CSV para compartir.

Es el mismo contenido que `data/processed/dataset_modelo.parquet`, que consumen los modelos.
Diccionario de variables: docs/diccionario_dataset.md. data/ no se versiona.
Uso: uv run --group analysis python scripts/export_dataset.py
"""
import shutil
from pathlib import Path

import pandas as pd

from traffic_gt.analysis.model_dataset import OUT, ROOT, validate_model_dataset

d = pd.read_parquet(OUT)
validate_model_dataset(d)
d["slot_local"] = d["slot_local"].dt.strftime("%Y-%m-%d %H:%M")
d["date"] = d["date"].dt.strftime("%Y-%m-%d")
d["requested_at_utc"] = d["requested_at_utc"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
out = ROOT / "data/export"
if out.exists():
    shutil.rmtree(out)  # solo se entrega un archivo: se borran los CSV sueltos de exportaciones anteriores
out.mkdir(parents=True)
f = out / f"dataset_modelo_guatemala_{d['date'].min()}_a_{d['date'].max()}.csv"
d.to_csv(f, index=False)
print(f"{len(d):,} filas × {d.shape[1]} columnas | {f.relative_to(ROOT)}")
