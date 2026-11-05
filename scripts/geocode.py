"""Geocodifica lugares de referencia (uso único para definir corredores).

Uso: GOOGLE_MAPS_API_KEY=... uv run python scripts/geocode.py "Lugar 1" "Lugar 2" ...
"""

import os
import sys

import httpx

key = os.environ["GOOGLE_MAPS_API_KEY"]
for q in sys.argv[1:]:
    r = httpx.get(
        "https://maps.googleapis.com/maps/api/geocode/json",
        params={"address": q, "region": "gt", "key": key},
        timeout=20,
    ).json()
    if r.get("status") != "OK":
        print(f"{q!r}: {r.get('status')} {r.get('error_message', '')}")
        continue
    res = r["results"][0]
    loc = res["geometry"]["location"]
    print(f"{q!r}: {loc['lat']:.5f},{loc['lng']:.5f} | {res['formatted_address']} | {res['types'][:2]}")
