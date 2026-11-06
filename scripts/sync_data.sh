#!/usr/bin/env bash
# Descarga los datos crudos desde GCS a data/raw y reconstruye data/processed/observations.parquet y panel.parquet
set -euo pipefail
cd "$(dirname "$0")/.."
gcloud storage rsync -r gs://investigacion-ciencia-de-datos-traffic-raw/raw data/raw --project=investigacion-ciencia-de-datos
uv run --group analysis python scripts/build_dataset.py
uv run --group analysis python -m traffic_gt.analysis.dataset
