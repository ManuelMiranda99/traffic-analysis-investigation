"""Dataset único de modelado (D-19): una fila por ruta × franja y banderas de eventos correctas."""

import pandas as pd

from traffic_gt.analysis.model_dataset import build_model_dataset, event_flags


def _panel():
    slots = pd.date_range("2026-11-05 05:00", periods=96, freq="10min", tz="America/Guatemala")
    rows = []
    for i in range(10):
        corr = f"c{i // 2 + 1}"
        for prov in ("google", "tomtom", "mapbox"):
            for k, s in enumerate(slots):
                rows.append(dict(
                    dataset="guatemala", route_id=f"{corr}_{'entrada' if i % 2 == 0 else 'salida'}", corridor_id=corr,
                    direction="entrada" if i % 2 == 0 else "salida", slot_local=s, date=pd.Timestamp("2026-11-05"),
                    dow=3, slot_idx=k, freq_min=10, duration_s=600.0, static_duration_s=None if prov == "mapbox" else 500.0,
                    distance_m=5000.0, provider=prov, requested_at_utc=s.tz_convert("UTC"), tti=1.2,
                    delay_tomtom_ff_s=90.0 if prov == "google" else None, typical_duration_s=550.0 if prov == "mapbox" else None,
                    delay_typical_s=50.0 if prov == "mapbox" else None, congestion_mean=0.3, congestion_high_share=0.1,
                    qc_missing_reason=pd.NA, qc_route_drift=False, qc_outlier=False, qc_late=False,
                ))
    p = pd.DataFrame(rows)
    p["delay_s"] = p["duration_s"] - p["static_duration_s"]
    return p


def test_one_row_per_route_slot_with_all_sources():
    cal = pd.DataFrame({"fecha": ["2026-11-05"], "dia_pago": [0], "black_friday": [0], "feriado": [0],
                        "vacaciones_escolares": [1]})
    ev = pd.DataFrame({"fecha": ["2026-11-05"], "hora_ini": ["13:00"], "hora_fin": ["15:00"], "corridor_id": ["c3"],
                       "sentido": ["entrada"], "tipo": ["otro"]})
    rev = pd.DataFrame({"fecha": ["2026-11-05"], "nota": [""]})
    d = build_model_dataset(_panel(), cal, None, ev, rev)
    assert len(d) == 10 * 96 and not d.duplicated(["route_id", "slot_local"]).any()
    assert (d["delay_s"] == 100).all() and (d["tomtom_free_flow_s"] == 500).all()
    assert (d["mapbox_typical_s"] == 550).all() and d["bitacora_revisada"].all()
    assert d["evento_atipico"].sum() == 12  # 13:00–14:50, solo c3 entrada
    assert not d["evento_programado"].any()


def test_event_flags_both_directions_and_programmed():
    s = pd.Series(pd.date_range("2026-11-05 17:50", periods=3, freq="10min", tz="America/Guatemala"))
    df = pd.DataFrame({"slot_local": s.repeat(2).reset_index(drop=True), "corridor_id": "c2", "direction": ["entrada", "salida"] * 3})
    ev = pd.DataFrame({"fecha": ["2026-11-05"] * 2, "hora_ini": ["18:00", None], "hora_fin": ["21:00", None],
                       "corridor_id": ["c2", "c2"], "sentido": ["ambos", "entrada"], "tipo": ["evento_masivo", "cierre_obra"]})
    f = event_flags(df, ev)
    assert f["evento_atipico"].tolist() == [True, False, True, True, True, True]
    assert f["evento_programado"].sum() == 5  # obra (todo el día, entrada) + evento masivo (ambos)
    assert f.loc[2, "evento_tipo"] == "evento_masivo;cierre_obra"


def test_periodos_d21():
    from traffic_gt.analysis.model_dataset import periodo
    h = pd.Series(["05:50", "06:00", "10:50", "11:00", "15:50", "16:00", "18:50", "19:00", "20:50"])
    assert periodo(h).tolist() == ["resto", "pico_am", "pico_am", "valle", "valle", "pico_pm", "pico_pm", "resto", "resto"]


def test_periodos_evaluate_igual_a_dataset():
    from traffic_gt.analysis.evaluate import PERIODS
    from traffic_gt.analysis.model_dataset import PERIODOS
    to_min = lambda h: int(h[:2]) * 60 + int(h[3:])
    assert PERIODS == [(n, to_min(a), to_min(b)) for n, a, b in PERIODOS]
