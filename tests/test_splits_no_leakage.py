"""Promesa P7: validación cronológica sin fuga (max(train) < min(test); features con información ≤ t)."""

import copy

import pytest

np = pytest.importorskip("numpy")
pd = pytest.importorskip("pandas")

from traffic_gt.analysis.features import design
from traffic_gt.analysis.models import get_model
from traffic_gt.analysis.panel import slot_grid, weekdays
from traffic_gt.analysis.splits import (
    SeriesMatrix,
    guatemala_folds,
    horizon_steps,
    targets,
    weekly_folds,
)


def toy_matrix(start="2026-11-04", end="2026-12-04", freq=10, seed=0):
    days = weekdays(start, end)
    rows = []
    rng = np.random.default_rng(seed)
    for rid, corr, dirn in [("c1_entrada", "c1", "entrada"), ("c1_salida", "c1", "salida"), ("c2_entrada", "c2", "entrada")]:
        g = slot_grid(days, freq, "America/Guatemala")
        g["route_id"], g["corridor_id"], g["direction"] = rid, corr, dirn
        g["delay_s"] = 300 * np.sin(g["slot_idx"] / 15) + rng.normal(0, 30, len(g))
        rows.append(g)
    p = pd.concat(rows, ignore_index=True)
    p["dataset"], p["freq_min"] = "guatemala", freq
    return SeriesMatrix.from_panel(p)


def test_guatemala_folds_dates():
    M = toy_matrix()
    folds = guatemala_folds(M.days)
    assert [f.name for f in folds] == ["fold1", "fold2", "fold3"]
    f1, f2 = folds[0], folds[1]
    assert M.days[f1.train[-1]] == pd.Timestamp("2026-11-13") and M.days[f1.test[0]] == pd.Timestamp("2026-11-16")
    assert M.days[f2.train[-1]] == pd.Timestamp("2026-11-20") and M.days[f2.test[-1]] == pd.Timestamp("2026-11-27")
    for f in folds:
        assert f.train.max() < f.test.min()


def test_weekly_folds_expanding_and_window():
    M = toy_matrix()
    for f in weekly_folds(M.days):
        assert f.train.max() < f.test.min() and f.train[0] == 0
    for f in weekly_folds(M.days, train_weeks=1):
        assert f.train.max() < f.test.min() and len(f.train) <= 5


def test_horizon_15_is_interpolated():
    assert horizon_steps(15, 10) == (1, 2) and horizon_steps(20, 10) == (2, 2)
    Y = np.arange(12, dtype=float).reshape(1, 1, 12)
    t15 = targets(Y, 15, 10)
    assert t15[0, 0, 0] == 1.5 and np.isnan(t15[0, 0, -2])  # no cruza el fin del día


def test_features_use_only_past_of_the_day():
    M = toy_matrix()
    fold = guatemala_folds(M.days)[0]
    d, o = fold.test[1], 40
    _, X = design(M, fold, 30)
    M2 = copy.deepcopy(M)
    M2.Y[:, d, o + 1:] = 1e6  # alterar el futuro del mismo día
    M2.Y[:, d + 1:] = -1e6  # y los días siguientes
    _, X2 = design(M2, fold, 30)
    np.testing.assert_array_equal(X[:, d, o], X2[:, d, o])
    assert not np.allclose(X[:, d, o + 1], X2[:, d, o + 1])  # la prueba sí detecta cambios


@pytest.mark.parametrize("name", ["ha", "ha_franja", "ha_pool", "persistencia", "naive_estacional", "sarima_fourier"])
def test_models_do_not_peek(name):
    M = toy_matrix()
    fold = guatemala_folds(M.days)[0]
    d_i, o = 1, 40  # segundo día de prueba, franja 40
    p1 = get_model(name).fit(M, fold).predict(M, fold, [10, 15, 60])
    M2 = copy.deepcopy(M)
    M2.Y[:, fold.test[d_i], o + 1:] = 1e6
    M2.Y[:, fold.test[d_i] + 1:] = 1e6
    p2 = get_model(name).fit(M2, fold).predict(M2, fold, [10, 15, 60])
    for h in p1:
        np.testing.assert_allclose(p1[h][:, d_i, o], p2[h][:, d_i, o])


def test_regresion_sin_rezagos_no_mira_el_dia_de_prueba():
    """D-22: la regresión sin rezagos no usa Y del día de prueba ni del futuro."""
    import pandas as pd

    from traffic_gt.analysis.models import get_model
    from traffic_gt.analysis.splits import Fold, SeriesMatrix

    rng = np.random.default_rng(0)
    R, D, S = 2, 4, 96
    Y = rng.normal(300, 60, (R, D, S))
    days = pd.bdate_range("2026-11-09", periods=D)
    ex = {"evento_programado": np.zeros((R, D, S)), "dia_pago": np.zeros((R, D, S))}
    M = SeriesMatrix(Y=Y, routes=["a", "b"], days=days, freq_min=10, dataset="t", corridor=["c", "c"],
                     direction=["entrada", "salida"], exog=ex)
    fold = Fold("f", np.arange(3), np.array([3]))
    for name in ("reg_lineal", "reg_lightgbm"):
        p1 = get_model(name).fit(M, fold).predict(M, fold, [10, 60])
        Y2 = Y.copy(); Y2[:, 3] = 0
        M2 = SeriesMatrix(Y=Y2, routes=M.routes, days=days, freq_min=10, dataset="t", corridor=M.corridor,
                          direction=M.direction, exog=ex)
        p2 = get_model(name).fit(M2, fold).predict(M2, fold, [10, 60])
        for h in (10, 60):
            np.testing.assert_allclose(p1[h], p2[h], equal_nan=True)


def _with_events(M):
    """Copia de M con un evento programado y uno imprevisto en el primer día de prueba (franjas 30–35)."""
    M = copy.deepcopy(M)
    d = guatemala_folds(M.days)[0].test[0]
    prog, imp, rev = (np.zeros_like(M.Y) for _ in range(3))
    prog[0, d, 30:36] = 1
    imp[1, d, 30:36] = 1
    rev[:] = 1
    M.exog = {"evento_programado": prog, "evento_atipico": imp, "bitacora_revisada": rev}
    return M, d


def test_evento_programado_en_franja_objetivo():
    """D-18: LightGBM usa el evento programado de la franja objetivo (se conoce de antemano)."""
    M, d = _with_events(toy_matrix())
    fold = guatemala_folds(M.days)[0]
    names, X = design(M, fold, 20)
    ev = X[..., names.index("evento_prog_t")]
    assert ev[0, d, 28] == 1 and ev[0, d, 27] == 0  # origen 28 + 2 pasos = franja 30
    names_sin, _ = design(M, fold, 20, exclude=("evento_prog_t",))
    assert "evento_prog_t" not in names_sin
    assert "evento_prog_t" not in design(toy_matrix(), fold, 20)[0]  # sin exógenas (Bogotá), no aparece


def test_eventos_imprevistos_no_entran_al_modelo():
    """D-18: `evento_atipico` (imprevistos) solo se usa para evaluar; no cambia las variables."""
    M, _ = _with_events(toy_matrix())
    fold = guatemala_folds(M.days)[0]
    M2 = copy.deepcopy(M)
    M2.exog["evento_atipico"] = np.ones_like(M.Y)
    np.testing.assert_array_equal(design(M, fold, 30)[1], design(M2, fold, 30)[1])


def test_forecast_table_marca_franjas_con_evento():
    from traffic_gt.analysis.evaluate import forecast_table

    M, d = _with_events(toy_matrix())
    fold = guatemala_folds(M.days)[0]
    preds = {"ha": get_model("ha").fit(M, fold).predict(M, fold, [10, 15])}
    df = forecast_table(M, fold, preds, [10, 15])
    sel = (df["route_id"] == M.routes[1]) & (df["date"] == M.days[d])
    on = df[sel & (df["horizon_min"] == 10)].set_index("origin_slot")["con_evento"]
    assert on[29] and on[34] and not on[28] and not on[35]
    on15 = df[sel & (df["horizon_min"] == 15)].set_index("origin_slot")["con_evento"]
    assert on15[28] and on15[34] and not on15[27]  # 15 min = franjas o+1 y o+2
    assert not df.loc[df["route_id"] == M.routes[0], "con_evento"].any()  # el programado no es imprevisto
    assert df["bitacora_revisada"].all()
