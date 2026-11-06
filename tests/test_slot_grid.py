"""Malla de Guatemala (dataset.py): huecos explicados, banderas y retrasos."""

import pytest

pd = pytest.importorskip("pandas")
np = pytest.importorskip("numpy")
pytest.importorskip("holidays")

from traffic_gt.analysis.dataset import (  # noqa: E402
    PROVIDERS,
    TZ,
    add_d2,
    build_panel,
    route_meta,
    study_days,
    validate_gt_panel,
)

DAYS = [pd.Timestamp("2026-11-05"), pd.Timestamp("2026-11-06")]


def _toy_obs() -> pd.DataFrame:
    """Observaciones completas de 2 días; luego se quitan o rompen algunas a propósito."""
    slots = pd.date_range("2026-11-05 05:00", "2026-11-05 20:50", freq="10min", tz=TZ)
    slots = slots.append(slots + pd.Timedelta(days=1))
    rows = []
    for _, r in route_meta().iterrows():
        for prov in PROVIDERS:
            for s in slots:
                rows.append(
                    {
                        "slot_local": s,
                        "route_id": r["route_id"],
                        "provider": prov,
                        "requested_at_utc": s.tz_convert("UTC") + pd.Timedelta(seconds=90),
                        "ok": True,
                        "http_status": 200,
                        "duration_s": 900.0,
                        "static_duration_s": np.nan if prov == "mapbox" else 600.0,
                        "distance_m": 8000.0,
                        "typical_duration_s": 800.0 if prov == "mapbox" else np.nan,
                    }
                )
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def panel():
    o = _toy_obs()
    s0 = pd.Timestamp("2026-11-05 05:00", tz=TZ)
    s_job = pd.Timestamp("2026-11-05 08:00", tz=TZ)  # el job no corrió
    s_fail = pd.Timestamp("2026-11-05 09:00", tz=TZ)  # falló una consulta de Google
    s_late = pd.Timestamp("2026-11-05 10:00", tz=TZ)
    r = "c1_roosevelt_entrada"
    o = o[o["slot_local"] != s_job]
    # Mapbox arranca 30 min después que el resto
    o = o[~((o["provider"] == "mapbox") & (o["slot_local"] < s0 + pd.Timedelta("30min")))]
    m = (o["slot_local"] == s_fail) & (o["route_id"] == r) & (o["provider"] == "google")
    o.loc[m, ["ok", "http_status", "duration_s"]] = [False, 500, np.nan]
    m = (o["slot_local"] == s_late) & (o["route_id"] == r) & (o["provider"] == "google")
    o.loc[m, "requested_at_utc"] += pd.Timedelta(minutes=4)
    o.loc[m, "distance_m"] = 9000.0  # deriva > 3 %
    o.loc[m, "duration_s"] = 2000.0  # > 3 × flujo libre
    return build_panel(o, days=DAYS)


def test_grid_complete_and_valid(panel):
    validate_gt_panel(panel)
    assert len(panel) == 2 * 96 * 10 * 3
    assert not panel.duplicated(["provider", "route_id", "slot_local"]).any()


def test_missing_reasons(panel):
    reasons = panel["qc_missing_reason"].value_counts().to_dict()
    assert reasons["job_no_corrio"] == 10 * 3  # una franja, todas las rutas y proveedores
    assert reasons["request_failed"] == 1
    assert reasons["antes_del_inicio"] == 3 * 10  # 3 franjas de Mapbox × 10 rutas
    assert panel.loc[panel["qc_missing_reason"].notna(), "duration_s"].isna().all()


def test_flags_and_delays(panel):
    g = panel[(panel["provider"] == "google") & (panel["route_id"] == "c1_roosevelt_entrada")]
    row = g[g["slot_local"] == pd.Timestamp("2026-11-05 10:00", tz=TZ)].iloc[0]
    assert row["qc_late"] and row["qc_route_drift"] and row["qc_outlier"]
    assert panel["qc_late"].sum() == 1 and panel["qc_route_drift"].sum() == 1
    ok = panel[(panel["provider"] == "google") & panel["duration_s"].eq(900.0)]
    assert (ok["delay_s"] == 300).all() and (ok["tti"] == 1.5).all()
    assert (ok["delay_tomtom_ff_s"] == 300).all()  # TomTom flujo libre = 600
    mb = panel[(panel["provider"] == "mapbox") & panel["duration_s"].notna()]
    assert (mb["delay_typical_s"] == 100).all() and mb["delay_s"].isna().all()


def test_d2_uses_only_training_days(panel):
    p = panel.copy()
    p.loc[p["date"] == DAYS[1], "duration_s"] = 100.0  # si D2 mirara el día de prueba, el p05 sería 100
    d2 = add_d2(p, train_days=[DAYS[0]])
    g = d2[(d2["provider"] == "google") & (d2["date"] == DAYS[1])]
    assert (g["delay_p05_s"] == 100.0 - 900.0).all()


def test_study_days_skip_unfinished_day():
    o = pd.DataFrame({"slot_local": [pd.Timestamp("2026-11-06 10:50", tz=TZ)]})
    days = study_days(o, now=pd.Timestamp("2026-11-06 11:00", tz=TZ))
    assert days[0] == pd.Timestamp("2026-11-04") and days[-1] == pd.Timestamp("2026-11-05")
    days = study_days(o, now=pd.Timestamp("2026-11-06 21:05", tz=TZ))
    assert days[-1] == pd.Timestamp("2026-11-06")
