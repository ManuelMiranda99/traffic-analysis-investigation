"""Reporte rápido del recolector: franjas recolectadas hoy, tasa de éxito y último retraso por ruta.

Uso: uv run python scripts/status.py [YYYY-MM-DD]
"""

import gzip
import json
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from google.cloud import storage

BUCKET = "investigacion-ciencia-de-datos-traffic-raw"
day = sys.argv[1] if len(sys.argv) > 1 else datetime.now(ZoneInfo("America/Guatemala")).strftime("%Y-%m-%d")
blobs = sorted(
    storage.Client(project="investigacion-ciencia-de-datos").list_blobs(BUCKET, prefix=f"raw/date={day}/"),
    key=lambda b: b.name,
)
if not blobs:
    sys.exit(f"{day}: sin datos (¿fin de semana o fuera de horario?)")
slots = {b.name.split("slot=")[1][:4] for b in blobs}
total = ok = 0
last = []
for b in blobs:
    recs = [json.loads(x) for x in gzip.decompress(b.download_as_bytes()).decode().splitlines()]
    total += len(recs)
    ok += sum(r["ok"] for r in recs)
    last = recs
print(f"{day}: {len(slots)} franjas de 96 esperadas | {ok}/{total} consultas ok | última franja {max(slots)}")
print("\nÚltima franja (Google):")
for r in last:
    if r["provider"] == "google" and r["ok"]:
        d = (r["duration_s"] - r["static_duration_s"]) / 60
        print(f"  {r['route_id']:28s} {r['duration_s'] / 60:5.1f} min  (retraso {d:+5.1f} min)")
    elif r["provider"] == "google":
        print(f"  {r['route_id']:28s} ERROR {r['http_status']}: {r.get('error')}")
