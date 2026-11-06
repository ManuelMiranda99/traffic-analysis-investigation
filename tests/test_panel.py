import pytest

pd = pytest.importorskip("pandas")
np = pytest.importorskip("numpy")

from traffic_gt.analysis.panel import PANEL_COLUMNS, slot_grid, slots_per_day, validate_panel, weekdays


def test_slots_per_day():
    assert slots_per_day(10) == 96  # Guatemala y PEMS-BAY: 05:00-20:50
    assert slots_per_day(15) == 64  # Bogotá: 05:00-20:45


def test_slot_grid_guatemala():
    days = weekdays("2026-11-02", "2026-11-08")  # lun-dom -> 5 días hábiles
    g = slot_grid(days, 10, "America/Guatemala")
    assert len(g) == 5 * 96
    first, last = g["slot_local"].iloc[0], g["slot_local"].iloc[95]
    assert (first.hour, first.minute) == (5, 0) and (last.hour, last.minute) == (20, 50)
    assert set(g["dow"]) == {0, 1, 2, 3, 4}


def _toy_panel():
    g = slot_grid(weekdays("2026-11-04", "2026-11-05"), 10, "America/Guatemala")
    g["dataset"], g["route_id"], g["corridor_id"], g["direction"], g["freq_min"] = "guatemala", "c1_e", "c1", "e", 10
    g["static_duration_s"], g["distance_m"] = 600.0, 5000.0
    g["duration_s"] = 600.0 + np.arange(len(g))
    g.loc[3, "duration_s"] = np.nan  # hueco explícito: válido
    g["delay_s"] = g["duration_s"] - g["static_duration_s"]
    return g[PANEL_COLUMNS]


def test_validate_ok_and_incomplete_grid():
    p = _toy_panel()
    validate_panel(p)
    with pytest.raises(AssertionError, match="malla incompleta"):
        validate_panel(p.drop(index=10))
