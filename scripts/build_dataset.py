"""Une los JSONL crudos (data/raw) en una tabla plana: data/processed/observations.parquet.

Columnas clave:
  slot_local          franja de 10 min (hora de Guatemala)
  provider            google | tomtom
  route_id            corredor_sentido
  duration_s          tiempo de viaje con tráfico
  static_duration_s   tiempo sin tráfico (flujo libre)
  delay_s             duration_s - static_duration_s
"""

import gzip
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
rows = []
for f in sorted((ROOT / "data/raw").rglob("*.jsonl.gz")):
    for line in gzip.decompress(f.read_bytes()).decode().splitlines():
        r = json.loads(line)
        r.pop("raw", None)
        r["source_file"] = f.name
        rows.append(r)
if not rows:
    raise SystemExit("No hay datos en data/raw (¿corriste scripts/sync_data.sh?)")
df = pd.DataFrame(rows)
df["slot_local"] = pd.to_datetime(df["slot_local"], utc=True).dt.tz_convert("America/Guatemala")
df["requested_at_utc"] = pd.to_datetime(df["requested_at_utc"], utc=True)
df["delay_s"] = df["duration_s"] - df["static_duration_s"]
# Si una franja se ejecutó dos veces (reintento manual), conservar la primera
df = df.sort_values("requested_at_utc").drop_duplicates(["slot_local", "provider", "route_id"], keep="first")
out = ROOT / "data/processed/observations.parquet"
out.parent.mkdir(parents=True, exist_ok=True)
df.to_parquet(out, index=False)
ok = df[df["ok"]]
print(
    f"{len(df):,} filas ({len(ok):,} ok) | franjas: {df['slot_local'].nunique():,} | "
    f"{df['slot_local'].min():%Y-%m-%d %H:%M} -> {df['slot_local'].max():%Y-%m-%d %H:%M} | {out.relative_to(ROOT)}"
)
