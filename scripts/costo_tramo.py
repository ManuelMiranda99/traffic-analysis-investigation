"""Horas perdidas y costo estimado por persona que recorre cada tramo (segunda parte de la pregunta; F5 tareas 1-2).

Trabajador de referencia (config/cost_params.yaml): sale hacia la ciudad a las 07:00 (sentido entrada) y regresa
a las 17:30 (sentido salida) por el mismo corredor, 21 días hábiles al mes, 1 persona por vehículo (P15).
Retraso por viaje = max(0, retraso de Google) en la franja de salida (D-20). El costo usa `analysis/cost.py`.

Salidas (reports/tables/):
- costo_tramo_dia.csv         una fila por corredor × día (retraso de ida y vuelta, horas y costo del día)
- costo_tramo_resumen.csv     por corredor: horas/día, horas/mes, Q/día, Q/mes (media y p25-p75 entre días),
                              desglose tiempo vs. combustible y % del salario (escenario base)
- costo_tramo_escenarios.csv  T8: Q/mes por corredor en la matriz 2 bases salariales × 3 fracciones del VTT
- costo_hora_salida.csv       costo medio por viaje según la hora de salida (cada 10 min), por ruta
- costo_error_pronostico.csv  diferencia en Q/día entre el costo calculado con el pronóstico SARIMA a 30 min
                              y con el retraso observado (fold 2, 23-27 nov)
Figuras (reports/figures/poster/): P10_costo_mensual.png, P11_costo_hora_salida.png, P12_escenarios.png

Uso: uv run --group analysis python scripts/costo_tramo.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from traffic_gt.analysis.cost import costo_horas, escenarios, horas_perdidas, load_yaml, params_from_yaml

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
FIG = ROOT / "reports" / "figures" / "poster"
PRED = ROOT / "data" / "backtests" / "guatemala" / "expanding_fold2" / "predictions.parquet"

INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, GRAY, PURPLE = "#2a78d6", "#eb6834", "#1baf7a", "#8a8984", "#7b5cc4"
plt.rcParams.update({
    "font.size": 12, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300,
    "savefig.bbox": "tight", "axes.titleweight": "bold", "axes.titlesize": 14, "axes.titlecolor": INK,
    "axes.titlelocation": "left", "legend.frameon": False,
})
SHORT = {"c1_roosevelt": "Roosevelt", "c2_ces": "Carretera a El Salvador", "c3_aguilar_batres": "Aguilar Batres",
         "c4_petapa": "Petapa", "c5_ca9_norte": "CA-9 Norte"}


def main() -> None:
    cfg = load_yaml()
    ref = cfg["viaje"]["trabajador_referencia"]
    h_in, h_out = ref["hora_entrada_salida"], ref["hora_salida_regreso"]
    p = params_from_yaml(cfg)  # escenario base: salario mínimo + bonificación, φ = 0.5

    d = pd.read_parquet(ROOT / "data" / "processed" / "dataset_modelo.parquet")
    d["ret_min"] = d["delay_s"] / 60

    # ---------------------------------------------------- trabajador de referencia, día a día
    ida = d[(d["direction"] == "entrada") & (d["hora"] == h_in)].set_index(["corridor_id", "date"])["ret_min"]
    vuelta = d[(d["direction"] == "salida") & (d["hora"] == h_out)].set_index(["corridor_id", "date"])["ret_min"]
    dia = pd.DataFrame({"retraso_ida_min": ida, "retraso_vuelta_min": vuelta}).dropna().reset_index()
    dia["horas_dia"] = horas_perdidas(dia["retraso_ida_min"]) + horas_perdidas(dia["retraso_vuelta_min"])
    c = costo_horas(dia["horas_dia"].to_numpy(), p)
    dia["costo_tiempo_q"], dia["costo_combustible_q"], dia["costo_dia_q"] = c["c_tiempo"], c["c_combustible"], c["c_total"]
    dia.round({c: 4 for c in dia.columns if c not in ("corridor_id", "date")}).to_csv(TABLES / "costo_tramo_dia.csv", index=False)

    g = dia.groupby("corridor_id")
    res = pd.DataFrame({
        "dias": g.size(),
        "retraso_ida_min": g["retraso_ida_min"].mean(),
        "retraso_vuelta_min": g["retraso_vuelta_min"].mean(),
        "min_dia": g["horas_dia"].mean() * 60,
        "horas_mes": g["horas_dia"].mean() * p.dias_mes,
        "horas_mes_p25": g["horas_dia"].quantile(0.25) * p.dias_mes,
        "horas_mes_p75": g["horas_dia"].quantile(0.75) * p.dias_mes,
        "costo_dia_q": g["costo_dia_q"].mean(),
        "costo_mes_q": g["costo_dia_q"].mean() * p.dias_mes,
        "costo_mes_p25_q": g["costo_dia_q"].quantile(0.25) * p.dias_mes,
        "costo_mes_p75_q": g["costo_dia_q"].quantile(0.75) * p.dias_mes,
        "costo_tiempo_mes_q": g["costo_tiempo_q"].mean() * p.dias_mes,
        "costo_combustible_mes_q": g["costo_combustible_q"].mean() * p.dias_mes,
    })
    res["prop_tiempo"] = res["costo_tiempo_mes_q"] / res["costo_mes_q"]
    res["pct_salario"] = res["costo_mes_q"] / p.salario_mensual * 100
    res["horas_anio"] = res["horas_mes"] * 12
    res["costo_anio_q"] = res["costo_mes_q"] * 12
    res = res.sort_values("costo_mes_q", ascending=False)
    res.round(3).to_csv(TABLES / "costo_tramo_resumen.csv")

    # ---------------------------------------------------- matriz de escenarios (T8)
    rows = []
    for s in escenarios(cfg):
        for cid, h in g["horas_dia"].mean().items():
            cm = costo_horas(h * s.dias_mes, s)
            rows.append({"corridor_id": cid, "base": s.base, "fraccion": s.fraccion, "vtt_q_h": s.vtt,
                         "costo_mes_q": cm["c_total"], "pct_salario": cm["c_total"] / s.salario_mensual * 100,
                         "prop_tiempo": cm["prop_tiempo"]})
    esc = pd.DataFrame(rows)
    esc.round(3).to_csv(TABLES / "costo_tramo_escenarios.csv", index=False)

    # ---------------------------------------------------- costo por viaje según la hora de salida
    d["horas"] = horas_perdidas(d["ret_min"])
    hs = d.groupby(["route_id", "corridor_id", "direction", "hora", "slot_idx"])["horas"].mean().reset_index()
    hs["costo_viaje_q"] = costo_horas(hs["horas"].to_numpy(), p)["c_total"]
    hs["min_perdidos"] = hs["horas"] * 60
    hs.round(4).to_csv(TABLES / "costo_hora_salida.csv", index=False)

    # ---------------------------------------------------- costo con el pronóstico vs. con lo observado
    pr = pd.read_parquet(PRED)
    pr = pr[(pr["model"].isin(["sarima", "ha"])) & (pr["horizon_min"] == 30)]
    hm = lambda s: int(s[:2]) * 60 + int(s[3:])
    sel = pd.concat([pr[(pr["direction"] == "entrada") & (pr["target_min"] == hm(h_in))],
                     pr[(pr["direction"] == "salida") & (pr["target_min"] == hm(h_out))]])
    agg = sel.assign(h_true=horas_perdidas(sel["y_true"] / 60), h_pred=horas_perdidas(sel["y_pred"] / 60)) \
        .groupby(["model", "corridor_id", "date"])[["h_true", "h_pred"]].sum()
    k = p.vtt / p.ocupacion + p.consumo_gal_h * p.precio_galon  # Q por hora perdida
    agg["error_q_dia"] = (agg["h_pred"] - agg["h_true"]) * k
    err = agg.groupby("model")["error_q_dia"].agg(mae_q_dia=lambda x: x.abs().mean(), sesgo_q_dia="mean")
    err["costo_obs_q_dia"] = agg.groupby("model")["h_true"].mean() * k
    err.round(3).to_csv(TABLES / "costo_error_pronostico.csv")

    figuras(res, hs, esc, p)
    pd.set_option("display.width", 200)
    print(f"Escenario base: {p.base}, φ = {p.fraccion}, VTT Q{p.vtt:.2f}/h + combustible "
          f"Q{p.consumo_gal_h * p.precio_galon:.2f}/h = Q{k:.2f} por hora perdida")
    print(res[["min_dia", "horas_mes", "costo_dia_q", "costo_mes_q", "prop_tiempo", "pct_salario"]].round(2))
    print(err.round(2))


def figuras(res: pd.DataFrame, hs: pd.DataFrame, esc: pd.DataFrame, p) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    # P10: horas y quetzales al mes por corredor (barra apilada tiempo + combustible, bigote p25-p75)
    r = res.iloc[::-1]
    names = [SHORT[c] for c in r.index]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4), sharey=True, gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axes[0]
    ax.barh(names, r["horas_mes"], color=PURPLE, height=0.6)
    ax.errorbar(r["horas_mes"], names, xerr=[r["horas_mes"] - r["horas_mes_p25"], r["horas_mes_p75"] - r["horas_mes"]],
                fmt="none", ecolor=INK2, capsize=4, linewidth=1.2)
    for i, v in enumerate(r["horas_mes"]):
        ax.text(r["horas_mes_p75"].iloc[i] + 0.4, i, f"{v:.1f} h", va="center", fontsize=12, fontweight="bold")
    ax.set_xlabel("Horas perdidas al mes")
    ax.set_title("Tiempo perdido al mes")
    ax.set_xlim(0, r["horas_mes_p75"].max() * 1.3)
    ax.tick_params(axis="y", length=0)
    ax = axes[1]
    ax.barh(names, r["costo_tiempo_mes_q"], color=BLUE, height=0.6, label="Valor del tiempo")
    ax.barh(names, r["costo_combustible_mes_q"], left=r["costo_tiempo_mes_q"], color=ORANGE, height=0.6,
            label="Combustible extra")
    for i, (v, pct) in enumerate(zip(r["costo_mes_q"], r["pct_salario"])):
        ax.text(v + 8, i, f"Q{v:,.0f}  ({pct:.1f} % del salario mínimo)", va="center", fontsize=11)
    ax.set_xlim(0, r["costo_mes_q"].max() * 1.75)
    ax.set_xlabel("Quetzales al mes")
    ax.set_title("Costo estimado al mes")
    ax.legend(loc="lower right", fontsize=10)
    for a in axes:
        a.grid(axis="x", color=GRID, linewidth=0.8)
        a.set_axisbelow(True)
    fig.suptitle(f"Una persona que sale a las 07:00 y regresa a las 17:30 por el mismo corredor "
                 f"({p.dias_mes} días hábiles)", x=0.01, ha="left", fontsize=15, fontweight="bold")
    fig.text(0.01, -0.04, "Barras de error: días típicos (p25-p75). Escenario base: salario mínimo + bonificación, "
             "tiempo valorado al 50 %, consumo en ralentí 0.24 gal/h × Q30.69.", fontsize=9, color=INK2)
    fig.tight_layout()
    fig.savefig(FIG / "P10_costo_mensual.png")
    plt.close(fig)

    # P11: costo por viaje según la hora de salida, 5 corredores × 2 sentidos
    fig, axes = plt.subplots(1, 5, figsize=(16, 3.6), sharey=True)
    for ax, (cid, name) in zip(axes, SHORT.items()):
        for direc, col, lab in (("entrada", BLUE, "Hacia la ciudad"), ("salida", ORANGE, "Desde la ciudad")):
            s = hs[(hs["corridor_id"] == cid) & (hs["direction"] == direc)].sort_values("slot_idx")
            ax.plot(5 + s["slot_idx"] / 6, s["costo_viaje_q"], color=col, linewidth=2.2, label=lab)
        ax.set_title(name if len(name) < 16 else "CES", fontsize=13)
        ax.set_xticks([6, 9, 12, 15, 18])
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Q por viaje")
    axes[0].legend(loc="upper left", fontsize=10)
    fig.supxlabel("Hora de salida", fontsize=12, color=INK2, y=-0.02)
    fig.suptitle("Costo promedio de un viaje según la hora de salida (escenario base, 4-27 nov)",
                 x=0.01, ha="left", fontweight="bold", fontsize=14)
    fig.tight_layout()
    fig.savefig(FIG / "P11_costo_hora_salida.png")
    plt.close(fig)

    # P11 por corredor: una imagen por corredor, mismo eje Y
    names = {"c1_roosevelt": "Roosevelt", "c2_ces": "Carretera a El Salvador", "c3_aguilar_batres": "Aguilar Batres",
             "c4_petapa": "Petapa", "c5_ca9_norte": "CA-9 Norte"}
    ymax = hs["costo_viaje_q"].max() * 1.08
    for cid, name in names.items():
        fig, ax = plt.subplots(figsize=(6.4, 3.8))
        for direc, col in (("entrada", BLUE), ("salida", ORANGE)):
            s = hs[(hs["corridor_id"] == cid) & (hs["direction"] == direc)].sort_values("slot_idx")
            ax.plot(5 + s["slot_idx"] / 6, s["costo_viaje_q"], color=col, linewidth=2.6)
        ax.set_ylim(0, ymax)
        ax.set_xlim(5, 21)
        ax.set_xticks([6, 9, 12, 15, 18, 21], ["6:00", "9:00", "12:00", "15:00", "18:00", "21:00"])
        ax.set_ylabel("Q por viaje")
        ax.set_title(name, fontsize=16)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        fig.savefig(FIG / f"P11_costo_{cid}.png")
        plt.close(fig)

    # P12: matriz de escenarios (Q/mes) para el corredor más costoso y el promedio de los 5
    piv = esc.pivot_table(index="corridor_id", columns=["base", "fraccion"], values="costo_mes_q")
    piv = piv.loc[res.index]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    im = ax.imshow(piv.to_numpy(), cmap="Purples", aspect="auto")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.iat[i, j]
            ax.text(j, i, f"Q{v:,.0f}", ha="center", va="center", fontsize=11,
                    color="white" if v > piv.to_numpy().max() * 0.6 else INK)
    bl = {"minimo": "Salario mínimo", "enei": "Ingreso promedio"}
    ax.set_xticks(range(piv.shape[1]), [f"{bl[b]}\n{int(f * 100)} % del salario" for b, f in piv.columns], fontsize=9)
    ax.set_yticks(range(piv.shape[0]), [SHORT[c] for c in piv.index])
    for s_ in ax.spines.values():
        s_.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Costo al mes según cómo se valore el tiempo (6 escenarios)")
    del im
    fig.savefig(FIG / "P12_escenarios.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
