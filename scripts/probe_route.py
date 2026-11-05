"""Muestra por qué calles pasa una ruta (Google, sin tráfico = SKU Essentials).

Uso:
  GOOGLE_MAPS_API_KEY=... uv run python scripts/probe_route.py ORIGEN DESTINO [VIA ...]
  (cada punto como "lat,lng")
"""

import os
import re
import sys

import httpx

from traffic_gt.providers import LatLng, Route, google_route

pts = [LatLng.parse(a) for a in sys.argv[1:]]
route = Route("probe", "x", pts[0], pts[-1], tuple(pts[1:-1]))
with httpx.Client(timeout=30) as c:
    r = google_route(c, os.environ["GOOGLE_MAPS_API_KEY"], route, traffic=False, probe=True)
if not r["ok"]:
    sys.exit(f"ERROR {r['http_status']}: {r['error']}")
print(f"distancia={r['distance_m'] / 1000:.1f} km  sin_trafico={r['static_duration_s'] / 60:.1f} min")
for leg in r["raw"]["routes"][0]["legs"]:
    for st in leg.get("steps", []):
        txt = st.get("navigationInstruction", {}).get("instructions", "")
        d = st.get("distanceMeters", 0)
        if d >= 150:  # omitir pasos cortos
            print(f"  {d / 1000:5.1f} km  {re.sub(r'\s+', ' ', txt)}")
