"""Caso calculado a mano para el método de costo (F3 tarea 4)."""

import math

import numpy as np
import pandas as pd
import pytest

from traffic_gt.analysis import cost

# w = Q20/h, φ = 0.5 → VTT = Q10/h; q = 0.24 gal/h; P = Q30/gal; N = 21; ocupación 1; salario Q4,000/mes
P = cost.CostParams(salario_hora=20.0, fraccion=0.5, consumo_gal_h=0.24, precio_galon=30.0,
                    dias_mes=21, ocupacion=1.0, salario_mensual=4000.0)


def test_viaje_a_mano():
    # 30 min de retraso → H = 0.5 h; C_t = 0.5 × 10 = 5.00; C_f = 0.5 × 0.24 × 30 = 3.60; total 8.60
    c = cost.costo_viaje(30, P)
    assert c["horas"] == pytest.approx(0.5)
    assert c["c_tiempo"] == pytest.approx(5.0)
    assert c["c_combustible"] == pytest.approx(3.6)
    assert c["c_total"] == pytest.approx(8.6)
    assert c["prop_tiempo"] == pytest.approx(5.0 / 8.6)


def test_retraso_negativo_se_trunca():
    assert cost.horas_perdidas(-10) == 0.0
    assert cost.costo_viaje(-10, P)["c_total"] == 0.0
    assert math.isnan(cost.costo_viaje(0, P)["prop_tiempo"])  # sin costo no hay proporción


def test_dia_y_mes_a_mano():
    # entrada 30 min, salida 18 min → H_día = 0.5 + 0.3 = 0.8 h; total día = 0.8 × (10 + 7.2) = 13.76
    d = cost.costo_dia(30, 18, P)
    assert d["horas"] == pytest.approx(0.8)
    assert d["c_total"] == pytest.approx(13.76)
    # mes: 21 × 13.76 = 288.96 → 7.224 % de Q4,000
    m = cost.costo_mes(30, 18, P)
    assert m["horas"] == pytest.approx(16.8)
    assert m["c_total"] == pytest.approx(288.96)
    assert m["pct_salario"] == pytest.approx(7.224)


def test_ocupacion_divide_solo_el_tiempo():
    c = cost.costo_viaje(30, P.con(ocupacion=2))
    assert c["c_tiempo"] == pytest.approx(2.5)
    assert c["c_combustible"] == pytest.approx(3.6)


def test_vectorizado_y_nan():
    c = cost.costo_viaje(np.array([60, -5, np.nan]), P)
    assert c["c_total"][0] == pytest.approx(17.2)
    assert c["c_total"][1] == 0.0
    assert np.isnan(c["c_total"][2])


def test_yaml_y_escenarios():
    base = cost.params_from_yaml()
    assert base.salario_hora == pytest.approx(4252.28 / 190.67)
    assert base.fraccion == 0.5 and base.ocupacion == 1
    esc = cost.escenarios()
    assert len(esc) == 6
    assert {(e.base, e.fraccion) for e in esc} == {(b, f) for b in ("minimo", "enei") for f in (0.3, 0.5, 1.0)}


def test_tabla_trabajador():
    perfil = pd.DataFrame({
        "corridor_id": ["c3", "c3"], "direction": ["entrada", "salida"],
        "hhmm": ["07:00", "17:30"], "retraso_min": [30.0, 18.0],
    })
    t = cost.tabla_trabajador(perfil, P)
    assert t.loc[0, "costo_mes_q"] == pytest.approx(288.96)
    assert t.loc[0, "costo_tiempo_mes_q"] == pytest.approx(21 * 0.8 * 10)
