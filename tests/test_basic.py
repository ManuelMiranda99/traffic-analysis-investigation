from datetime import datetime

from traffic_gt.collector import TZ, in_window, load_routes
from traffic_gt.geo import decode_polyline


def test_decode_polyline_known_value():
    # Ejemplo oficial de la documentación de Google
    pts = decode_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@")
    assert pts == [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]


def test_window():
    assert in_window(datetime(2026, 11, 4, 5, 0, tzinfo=TZ))  # miércoles 05:00
    assert in_window(datetime(2026, 11, 4, 20, 50, tzinfo=TZ))
    assert not in_window(datetime(2026, 11, 4, 21, 0, tzinfo=TZ))
    assert not in_window(datetime(2026, 11, 7, 12, 0, tzinfo=TZ))  # sábado


def test_corridors_config():
    routes = load_routes("config/corridors.json")
    assert len(routes) == 10
    assert all(len(r.via) == 3 and r.supporting_points for r, _ in routes)
