"""Clientes de Google Routes API y TomTom Routing API.

Cada función devuelve un diccionario plano con los campos que se analizan
(duración con tráfico, duración sin tráfico, distancia) más la respuesta cruda
para reproducibilidad.

Facturación (nov-2026):
- Google: routingPreference=TRAFFIC_AWARE con <=10 waypoints intermedios se cobra
  como "Compute Routes Pro" (5,000 gratis/mes, luego USD 10 por 1,000).
  TRAFFIC_UNAWARE se cobra como "Essentials" (10,000 gratis/mes); solo se usa en
  `probe` para revisar corredores.
- TomTom: 20,000 solicitudes gratis/mes para Routing. SIN tráfico en vivo en Guatemala
  (solo sirve como flujo libre independiente).
- Mapbox: Directions (perfil driving-traffic) ~100,000 solicitudes gratis/mes. Tiene datos
  de congestión en Guatemala, pero no devuelve tiempo de flujo libre: devuelve el tiempo
  actual, el típico para esa hora y el nivel de congestión por segmento (0-100).
  driving-traffic admite como máximo 3 coordenadas (origen, 1 punto intermedio, destino).
- HERE: probado el 2026-11-04 y descartado (sin tráfico en Guatemala).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import httpx

GOOGLE_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
TOMTOM_URL = "https://api.tomtom.com/routing/1/calculateRoute/{locations}/json"
MAPBOX_URL = "https://api.mapbox.com/directions/v5/mapbox/driving-traffic/{coords}"

GOOGLE_FIELDS_COLLECT = "routes.duration,routes.staticDuration,routes.distanceMeters"
GOOGLE_FIELDS_PROBE = (
    "routes.duration,routes.staticDuration,routes.distanceMeters,routes.polyline.encodedPolyline,"
    "routes.legs.steps.navigationInstruction,routes.legs.steps.distanceMeters"
)


@dataclass(frozen=True)
class LatLng:
    lat: float
    lng: float
    heading: int | None = None  # rumbo del tráfico (0-359); ayuda a caer en el carril correcto

    @classmethod
    def parse(cls, value: str | list | tuple) -> LatLng:
        if isinstance(value, str):
            lat, lng = (float(x) for x in value.split(","))
        else:
            lat, lng = (float(x) for x in value)
        return cls(lat, lng)

    def google(self) -> dict:
        loc: dict = {"latLng": {"latitude": self.lat, "longitude": self.lng}}
        if self.heading is not None:
            loc["heading"] = int(self.heading) % 360
        return {"location": loc}

    def tomtom(self) -> str:
        return f"{self.lat:.6f},{self.lng:.6f}"


@dataclass(frozen=True)
class Route:
    corridor_id: str
    direction: str  # "entrada" (hacia el centro) | "salida"
    origin: LatLng
    destination: LatLng
    via: tuple[LatLng, ...] = ()
    # Geometría completa (decimada) para que TomTom recorra exactamente el mismo trayecto.
    supporting_points: tuple[tuple[float, float], ...] = ()

    @property
    def route_id(self) -> str:
        return f"{self.corridor_id}_{self.direction}"


def _seconds(value: str | None) -> float | None:
    # Google devuelve duraciones como "1234s"
    if value is None:
        return None
    return float(value.rstrip("s"))


def _request_with_retry(fn, retries: int = 1, backoff: float = 3.0) -> httpx.Response:
    """Reintenta solo en errores de red o 5xx/429. Los 4xx no se reintentan."""
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = fn()
            if resp.status_code < 500 and resp.status_code != 429:
                return resp
            last_exc = None
            if attempt == retries:
                return resp
        except httpx.TransportError as exc:
            last_exc = exc
            if attempt == retries:
                raise
        time.sleep(backoff * (attempt + 1))
    raise RuntimeError("unreachable") from last_exc


def google_route(
    client: httpx.Client, key: str, route: Route, *, traffic: bool = True, probe: bool = False
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "origin": route.origin.google(),
        "destination": route.destination.google(),
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE" if traffic else "TRAFFIC_UNAWARE",
        "computeAlternativeRoutes": False,
        "languageCode": "es-419",
        "units": "METRIC",
    }
    if route.via:
        body["intermediates"] = [{**p.google(), "via": True} for p in route.via]
    headers = {
        "X-Goog-Api-Key": key,
        "X-Goog-FieldMask": GOOGLE_FIELDS_PROBE if probe else GOOGLE_FIELDS_COLLECT,
    }
    resp = _request_with_retry(lambda: client.post(GOOGLE_URL, json=body, headers=headers))
    raw = _safe_json(resp)
    out: dict[str, Any] = {"provider": "google", "http_status": resp.status_code, "raw": raw}
    routes = raw.get("routes") if isinstance(raw, dict) else None
    if resp.status_code == 200 and routes:
        r0 = routes[0]
        out.update(
            ok=True,
            duration_s=_seconds(r0.get("duration")),
            static_duration_s=_seconds(r0.get("staticDuration")),
            distance_m=r0.get("distanceMeters"),
        )
    else:
        out.update(ok=False, error=_error_text(raw))
    return out


def tomtom_route(client: httpx.Client, key: str, route: Route) -> dict[str, Any]:
    if route.supporting_points:
        points = [route.origin, route.destination]
    else:
        points = [route.origin, *route.via, route.destination]
    url = TOMTOM_URL.format(locations=":".join(p.tomtom() for p in points))
    params = {
        "key": key,
        "traffic": "true",
        "travelMode": "car",
        "routeType": "fastest",
        "departAt": "now",
        "computeTravelTimeFor": "all",
        "routeRepresentation": "summaryOnly",
    }
    if route.supporting_points:
        body = {
            "supportingPoints": [{"latitude": lat, "longitude": lng} for lat, lng in route.supporting_points]
        }
        resp = _request_with_retry(lambda: client.post(url, params=params, json=body))
    else:
        resp = _request_with_retry(lambda: client.get(url, params=params))
    raw = _safe_json(resp)
    out: dict[str, Any] = {"provider": "tomtom", "http_status": resp.status_code, "raw": raw}
    routes = raw.get("routes") if isinstance(raw, dict) else None
    if resp.status_code == 200 and routes:
        s = routes[0]["summary"]
        out.update(
            ok=True,
            duration_s=float(s["travelTimeInSeconds"]),
            static_duration_s=_float_or_none(s.get("noTrafficTravelTimeInSeconds")),
            historic_duration_s=_float_or_none(s.get("historicTrafficTravelTimeInSeconds")),
            traffic_delay_s=_float_or_none(s.get("trafficDelayInSeconds")),
            distance_m=s.get("lengthInMeters"),
        )
    else:
        out.update(ok=False, error=_error_text(raw))
    return out


def mapbox_route(client: httpx.Client, token: str, route: Route) -> dict[str, Any]:
    # Solo se usa el punto intermedio central (límite de 3 coordenadas en driving-traffic).
    mid = route.via[len(route.via) // 2] if route.via else None
    points = [route.origin, *([mid] if mid else []), route.destination]
    url = MAPBOX_URL.format(coords=";".join(f"{p.lng:.6f},{p.lat:.6f}" for p in points))
    params = {
        "access_token": token,
        "overview": "false",
        "annotations": "congestion_numeric",
        "waypoints": f"0;{len(points) - 1}",  # el intermedio es de paso, no parada
    }
    resp = _request_with_retry(lambda: client.get(url, params=params))
    raw = _safe_json(resp)
    out: dict[str, Any] = {"provider": "mapbox", "http_status": resp.status_code, "raw": raw}
    routes = raw.get("routes") if isinstance(raw, dict) else None
    if resp.status_code == 200 and routes:
        r0 = routes[0]
        cong = [x for leg in r0.get("legs", []) for x in leg.get("annotation", {}).get("congestion_numeric", [])]
        known = [x for x in cong if x is not None]
        out.update(
            ok=True,
            duration_s=float(r0["duration"]),
            static_duration_s=None,  # Mapbox no expone flujo libre
            typical_duration_s=_float_or_none(r0.get("duration_typical")),
            distance_m=r0.get("distance"),
            congestion_known_share=len(known) / len(cong) if cong else None,
            congestion_mean=sum(known) / len(known) if known else None,
            congestion_high_share=sum(x >= 60 for x in known) / len(known) if known else None,
        )
    else:
        out.update(ok=False, error=_error_text(raw))
    return out


def _safe_json(resp: httpx.Response) -> Any:
    try:
        return resp.json()
    except ValueError:
        return {"text": resp.text[:2000]}


def _error_text(raw: Any) -> str:
    if isinstance(raw, dict):
        err = raw.get("error") or raw.get("detailedError") or raw
        return str(err)[:500]
    return str(raw)[:500]


def _float_or_none(v: Any) -> float | None:
    return None if v is None else float(v)
