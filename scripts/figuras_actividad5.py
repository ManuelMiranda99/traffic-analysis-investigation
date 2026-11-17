"""Figuras del avance preliminar (Actividad 5): histograma del retraso, concordancia entre fuentes y
error de los modelos frente a la línea base.

Uso: uv run python scripts/figuras_actividad5.py
Entradas: data/processed/dataset_modelo.parquet (4-13 nov) y reports/tables/decision_sarima.csv.
Salidas: reports/figures/A5_*.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "figures"

INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, GRAY = "#2a78d6", "#eb6834", "#1baf7a", "#8a8984"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150,
    "savefig.bbox": "tight", "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlecolor": INK,
})


def histograma(d: pd.DataFrame) -> None:
    y = d["delay_s"].dropna() / 60
    med, neg = y.median(), (y < 0).mean()
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.hist(y, bins=np.arange(-6, 74, 2), color=BLUE, edgecolor="white", linewidth=1)
    ax.axvline(med, color=INK, linewidth=1.5, linestyle="--")
    ax.text(med + 1, ax.get_ylim()[1] * 0.92, f"Mediana: {med:.1f} min", color=INK)
    ax.axvline(0, color=INK2, linewidth=1)
    ax.annotate(f"{neg:.0%} de las observaciones bajo 0:\nGoogle estima menos tiempo que\nsu referencia \"sin tráfico\"",
                xy=(-3, 310), xytext=(45, ax.get_ylim()[1] * 0.55), color=INK2, fontsize=8,
                arrowprops={"arrowstyle": "->", "color": INK2, "linewidth": 0.8})
    ax.set_xlabel("Retraso (minutos) = tiempo con tráfico − tiempo sin tráfico (Google)")
    ax.set_ylabel("Número de observaciones")
    ax.set_title(f"Distribución del retraso, 10 rutas, 4-13 nov (n = {len(y):,})")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.savefig(OUT / "A5_histograma_retraso.png")
    plt.close(fig)


def concordancia(d: pd.DataFrame) -> None:
    cols = {
        "delay_s": "Retraso Google",
        "mapbox_duration_s": "Duración Mapbox",
        "mapbox_congestion_mean": "Congestión Mapbox",
        "mapbox_delay_typical_s": "Mapbox vs. su típico",
        "lluvia_mm": "Lluvia",
    }
    # Spearman dentro de cada ruta y mediana de las 10: evita que la correlación se infle solo porque
    # unas rutas son más largas que otras.
    per = [g[list(cols)].corr("spearman").to_numpy() for _, g in d.groupby("route_id")]
    c = pd.DataFrame(np.nanmedian(np.stack(per), axis=0), index=cols.values(), columns=cols.values())
    n = len(c)
    mask = np.triu(np.ones((n, n), bool), k=1)
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    im = ax.imshow(np.ma.masked_array(c.to_numpy(), mask), cmap="Blues", vmin=0, vmax=1)
    for i in range(n):
        for j in range(i + 1):
            v = c.iat[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", color="white" if v > 0.6 else INK, fontsize=9)
    ax.set_xticks(range(n), c.columns, rotation=30, ha="right")
    ax.set_yticks(range(n), c.index)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.03)
    cb.set_label("Correlación de Spearman (0 = nada, 1 = suben y bajan juntas)", color=INK2, fontsize=8)
    cb.outline.set_visible(False)
    ax.set_title("Concordancia entre fuentes (mediana de las 10 rutas)")
    fig.savefig(OUT / "A5_heatmap_concordancia.png")
    plt.close(fig)
    c.round(2).to_csv(ROOT / "reports" / "tables" / "A5_concordancia_spearman.csv")


def error_vs_base(t: pd.DataFrame) -> None:
    series = [
        ("ha", "Promedio histórico (línea base)", GRAY, "--"),
        ("persistencia", "Persistencia (último valor)", AQUA, "-"),
        ("gbm", "LightGBM", ORANGE, "-"),
        ("sarima", "SARIMA estacional", BLUE, "-"),
    ]
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for m, label, col, ls in series:
        g = t[t["model"] == m].sort_values("horizon_min")
        ax.plot(g["horizon_min"], g["mae_min"], color=col, linestyle=ls, linewidth=2, marker="o",
                markersize=5, label=label)
        last = g.iloc[-1]
        dy = {"gbm": 4, "sarima": -4}.get(m, 0)
        ax.annotate(f"{last['mae_min']:.1f}", (last["horizon_min"], last["mae_min"]), xytext=(6, dy),
                    textcoords="offset points", va="center", color=INK, fontsize=9)
    ax.set_xticks([10, 15, 20, 30, 60])
    ax.set_xlabel("¿Con cuánta anticipación se pronostica? (minutos)")
    ax.set_ylabel("Error promedio, MAE (minutos)")
    ax.set_ylim(0, 6.3)
    ax.set_title("Error de pronóstico por horizonte (más bajo = mejor)")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.savefig(OUT / "A5_error_vs_linea_base.png")
    plt.close(fig)

    # Reducción del error frente a la línea base (skill × 100), 15 y 60 min
    ms = [("persistencia", "Persistencia", AQUA), ("gbm", "LightGBM", ORANGE), ("sarima", "SARIMA estacional", BLUE)]
    fig, axes = plt.subplots(1, 2, figsize=(7, 2.6), sharey=True)
    for ax, h in zip(axes, (15, 60)):
        sub = t[t["horizon_min"] == h].set_index("model")
        vals = [100 * sub.at[m, "skill_vs_ha"] for m, _, _ in ms]
        ax.barh([lab for _, lab, _ in ms], vals, color=[c for _, _, c in ms], height=0.55)
        ax.axvline(0, color=INK, linewidth=1)
        for i, v in enumerate(vals):
            ax.text(v + (1.5 if v >= 0 else -1.5), i, f"{v:+.0f} %", va="center",
                    ha="left" if v >= 0 else "right", color=INK, fontsize=9)
        ax.set_xlim(-30, 70)
        ax.set_title(f"A {h} minutos")
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    axes[0].invert_yaxis()
    fig.supxlabel("% menos error que el promedio histórico (negativo = peor que la línea base)",
                  fontsize=9, color=INK2)
    fig.tight_layout()
    fig.savefig(OUT / "A5_mejora_vs_linea_base.png")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(ROOT / "data" / "processed" / "dataset_modelo.parquet")
    d = d[d["date"] <= "2026-11-13"]
    t = pd.read_csv(ROOT / "reports" / "tables" / "decision_sarima.csv")
    histograma(d)
    concordancia(d)
    error_vs_base(t)
    print("Figuras en", OUT)


if __name__ == "__main__":
    main()
