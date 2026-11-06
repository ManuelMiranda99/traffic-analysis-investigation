"""Calendario y alineación de la lluvia con las franjas (context.py)."""

import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("holidays")

from traffic_gt.analysis.context import TZ, build_calendar, pay_days, rain_at_slots  # noqa: E402


def test_pay_days_weekend_rule():
    # 15-nov-2026 es domingo -> viernes 13; 30-nov es lunes; 31-oct es sábado -> viernes 30
    assert pay_days("2026-10-01", "2026-11-30") == {
        pd.Timestamp(d) for d in ["2026-10-15", "2026-10-30", "2026-11-13", "2026-11-30"]
    }


def test_calendar_period():
    cal = build_calendar()
    assert len(cal) == 23 and cal["fecha"].iloc[0] == "2026-11-04" and cal["fecha"].iloc[-1] == "2026-12-04"
    assert cal["dow"].between(0, 4).all()
    assert cal.loc[cal["black_friday"] == 1, "fecha"].tolist() == ["2026-11-27"]
    assert cal["feriado"].sum() == 0 and (cal["vacaciones_escolares"] == 1).all()


def test_rain_uses_only_past_hours():
    rain = pd.DataFrame(
        {
            "corridor_id": "c1",
            "hour_local": pd.date_range("2026-11-05 07:00", periods=3, freq="h", tz=TZ),
            "precip_mm": [1.0, 2.0, 3.0],  # 07:00 = lluvia 06-07; 08:00 = 07-08; 09:00 = 08-09
        }
    )
    slots = pd.DatetimeIndex(["2026-11-05 07:50", "2026-11-05 08:00", "2026-11-05 08:10"]).tz_localize(TZ)
    panel = pd.DataFrame({"corridor_id": "c1", "slot_local": slots}, index=[10, 11, 12])
    r = rain_at_slots(panel, rain)
    assert r.tolist() == [1.0, 2.0, 2.0] and r.index.tolist() == [10, 11, 12]
