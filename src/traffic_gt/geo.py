"""Utilidades geográficas: polilíneas de Google, rumbos y muestreo por distancia."""

from __future__ import annotations

import math


def decode_polyline(encoded: str) -> list[tuple[float, float]]:
    """Decodifica el formato de polilínea codificada de Google (precisión 1e-5)."""
    points, index, lat, lng = [], 0, 0, 0
    while index < len(encoded):
        for is_lng in (False, True):
            result, shift = 0, 0
            while True:
                b = ord(encoded[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            delta = ~(result >> 1) if result & 1 else result >> 1
            if is_lng:
                lng += delta
            else:
                lat += delta
        points.append((lat / 1e5, lng / 1e5))
    return points


def haversine_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    r = 6_371_000.0
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def bearing_deg(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    y = math.sin(lo2 - lo1) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def cumulative(points: list[tuple[float, float]]) -> list[float]:
    acc = [0.0]
    for p, q in zip(points, points[1:]):
        acc.append(acc[-1] + haversine_m(p, q))
    return acc


def point_at_fraction(points, frac: float) -> tuple[tuple[float, float], float]:
    """Punto a una fracción de la longitud total y el rumbo de la vía en ese punto."""
    acc = cumulative(points)
    target = acc[-1] * frac
    for i in range(1, len(points)):
        if acc[i] >= target:
            return points[i], bearing_deg(points[i - 1], points[i])
    return points[-1], bearing_deg(points[-2], points[-1])


def decimate(points, every_m: float = 150.0) -> list[tuple[float, float]]:
    """Reduce la polilínea a un punto cada ~`every_m` metros (conserva extremos)."""
    out, since = [points[0]], 0.0
    for p, q in zip(points, points[1:]):
        since += haversine_m(p, q)
        if since >= every_m:
            out.append(q)
            since = 0.0
    if out[-1] != points[-1]:
        out.append(points[-1])
    return out


def offset_point(p: tuple[float, float], bearing: float, meters: float) -> tuple[float, float]:
    """Desplaza un punto `meters` metros en la dirección `bearing` (grados)."""
    r = 6_371_000.0
    la1, lo1, b = math.radians(p[0]), math.radians(p[1]), math.radians(bearing)
    d = meters / r
    la2 = math.asin(math.sin(la1) * math.cos(d) + math.cos(la1) * math.sin(d) * math.cos(b))
    lo2 = lo1 + math.atan2(
        math.sin(b) * math.sin(d) * math.cos(la1), math.cos(d) - math.sin(la1) * math.sin(la2)
    )
    return math.degrees(la2), math.degrees(lo2)
