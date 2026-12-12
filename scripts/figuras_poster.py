"""Figuras para el póster final, con el corte de datos (4-27 nov) y el fold 2 sumativo (prueba 23-27 nov).

Mismo estilo que las figuras de la Actividad 5, con letra más grande y 300 dpi para impresión.

Uso: uv run --group analysis python scripts/figuras_poster.py
Entradas: data/processed/dataset_modelo.parquet, data/backtests/guatemala/expanding_fold2/predictions.parquet,
          config/corridors.json (trazos de las rutas).
Salidas: reports/figures/poster/P*.png y reports/tables/poster_*.csv
          (P9m/P9e: el mapa y el error por ruta de P9 por separado, a 30 min)
Mapa base: teselas de OpenStreetMap (© OpenStreetMap contributors), en caché en data/cache/tiles/.
"""

from __future__ import annotations

import io
import json
import math
from pathlib import Path

import httpx
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import patheffects as pe
from matplotlib.colors import LinearSegmentedColormap, Normalize
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "figures" / "poster"
TABLES = ROOT / "reports" / "tables"
PRED = ROOT / "data" / "backtests" / "guatemala" / "expanding_fold2" / "predictions.parquet"
TILE_CACHE = ROOT / "data" / "cache" / "tiles"

INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, GRAY, PURPLE = "#2a78d6", "#eb6834", "#1baf7a", "#8a8984", "#7b5cc4"

plt.rcParams.update({
    "font.size": 12, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100,
    "savefig.dpi": 300, "savefig.bbox": "tight", "axes.titleweight": "bold", "axes.titlesize": 14,
    "axes.titlecolor": INK, "axes.titlelocation": "left", "legend.frameon": False,
})

CORR = {
    "c1_roosevelt": "Roosevelt", "c2_ces": "Carretera a El Salvador", "c3_aguilar_batres": "Aguilar Batres",
    "c4_petapa": "Petapa", "c5_ca9_norte": "CA-9 Norte",
}
SHORT = {"c1_roosevelt": "Roosevelt", "c2_ces": "CES", "c3_aguilar_batres": "Aguilar Batres",
         "c4_petapa": "Petapa", "c5_ca9_norte": "CA-9 Norte"}
MODELS = [  # (id, etiqueta, color, estilo)
    ("ha", "Promedio histórico (línea base)", GRAY, "--"),
    ("persistencia", "Persistencia (último valor)", AQUA, "-"),
    ("gbm", "LightGBM", ORANGE, "-"),
    ("sarima", "SARIMA estacional", BLUE, "-"),
]
TEST_TXT = "prueba 23-27 nov"
CORTE = pd.Timestamp("2026-11-27")  # último día del corte de datos (D-25)


def route_label(route_id: str) -> str:
    c, d = route_id.rsplit("_", 1)
    return f"{SHORT[c]} ({d})"


def route_order(d: pd.DataFrame) -> list[str]:
    return sorted(d["route_id"].unique())


# ---------------------------------------------------------------- descriptivas (todo el corte)

def heatmap(d: pd.DataFrame) -> None:
    n_days = d["date"].nunique()
    p = (d.assign(m=d["delay_s"].clip(lower=0) / 60)
         .pivot_table(index="route_id", columns="slot_idx", values="m", aggfunc="median"))
    p = p.loc[route_order(d)]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    cmap = LinearSegmentedColormap.from_list("ret", ["#fbfaf6", "#fde3a7", "#f5a04a", "#e0452b", "#7d0b22"])
    im = ax.imshow(p.to_numpy(), aspect="auto", cmap=cmap, vmin=0, vmax=45, interpolation="nearest")
    ax.set_yticks(range(len(p)), [route_label(r) for r in p.index])
    xt = np.arange(0, p.shape[1], 12)
    ax.set_xticks(xt, [f"{5 + i // 6:02d}:00" for i in xt])
    for i in range(1, len(p), 2):
        if i < len(p) - 1:
            ax.axhline(i + 0.5, color="white", linewidth=3)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_xlabel("Hora de salida")
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.015, extend="max")
    cb.set_label("Retraso mediano (min)")
    cb.outline.set_visible(False)
    ax.set_title(f"Retraso mediano por ruta y hora ({n_days} días hábiles, 4-27 nov)")
    fig.savefig(OUT / "P1_heatmap_retraso.png")
    plt.close(fig)


def perfiles(d: pd.DataFrame) -> None:
    """Perfil diario mediano (banda p25-p75) por corredor, entrada vs. salida."""
    x = d.assign(m=d["delay_s"] / 60, h=5 + d["slot_idx"] / 6)
    fig, axes = plt.subplots(1, 5, figsize=(16, 3.6), sharey=True)
    for ax, (cid, name) in zip(axes, SHORT.items()):
        for direc, col in (("entrada", BLUE), ("salida", ORANGE)):
            g = x[(x["corridor_id"] == cid) & (x["direction"] == direc)].groupby("h")["m"]
            q = g.quantile([0.25, 0.5, 0.75]).unstack()
            ax.fill_between(q.index, q[0.25], q[0.75], color=col, alpha=0.18, linewidth=0)
            ax.plot(q.index, q[0.5], color=col, linewidth=2, label=f"Hacia la ciudad ({direc})"
                    if direc == "entrada" else f"Desde la ciudad ({direc})")
        ax.axhline(0, color=INK2, linewidth=0.8)
        ax.set_title(name, fontsize=13)
        ax.set_xticks([6, 9, 12, 15, 18])
        ax.set_xticklabels(["6", "9", "12", "15", "18"])
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("Retraso (min)")
    fig.supxlabel("Hora de salida", fontsize=12, color=INK2, y=-0.02)
    axes[0].legend(loc="upper left", fontsize=10)
    fig.suptitle("Perfil diario del retraso: mediana y rango intercuartil (Google, 4-27 nov)",
                 x=0.01, ha="left", fontweight="bold", fontsize=14)
    fig.tight_layout()
    fig.savefig(OUT / "P2_perfiles_corredor.png")
    plt.close(fig)


def perfiles_individuales(d: pd.DataFrame, figsize=(6.4, 3.8), sufijo: str = "", fs: float = 12) -> None:
    """Una imagen por corredor (P2_perfil_<corredor><sufijo>.png), mismo eje Y, para acomodarlas en una cuadrícula.

    `figsize=(5.0, 2.55), sufijo="_poster", fs=13` es la versión del póster final (columna de ~790 px).
    """
    x = d.assign(m=d["delay_s"] / 60, h=5 + d["slot_idx"] / 6)
    for cid in SHORT:
        fig, ax = plt.subplots(figsize=figsize)
        for direc, col in (("entrada", BLUE), ("salida", ORANGE)):
            g = x[(x["corridor_id"] == cid) & (x["direction"] == direc)].groupby("h")["m"]
            q = g.quantile([0.25, 0.5, 0.75]).unstack()
            ax.fill_between(q.index, q[0.25], q[0.75], color=col, alpha=0.18, linewidth=0)
            ax.plot(q.index, q[0.5], color=col, linewidth=2.6)
        ax.axhline(0, color=INK2, linewidth=0.8)
        ax.set_ylim(-6, 60)
        ax.set_xlim(5, 21)
        ax.set_xticks([6, 9, 12, 15, 18, 21], ["6:00", "9:00", "12:00", "15:00", "18:00", "21:00"])
        ax.set_yticks([0, 20, 40, 60])
        ax.tick_params(labelsize=fs)
        ax.set_ylabel("Retraso (min)", fontsize=fs)
        ax.set_title(CORR[cid], fontsize=fs + 4)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        fig.savefig(OUT / f"P2_perfil_{cid}{sufijo}.png")
        plt.close(fig)


def histograma(d: pd.DataFrame) -> None:
    y = d["delay_s"].dropna() / 60
    med, neg = y.median(), (y < 0).mean()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hist(y, bins=np.arange(-6, 76, 2), color=BLUE, edgecolor="white", linewidth=1)
    ax.axvline(med, color=INK, linewidth=1.5, linestyle="--")
    ax.text(med + 1, ax.get_ylim()[1] * 0.92, f"Mediana: {med:.1f} min", color=INK)
    ax.axvline(0, color=INK2, linewidth=1)
    ax.text(40, ax.get_ylim()[1] * 0.55, f"{neg:.0%} de las observaciones bajo 0:\nGoogle estima menos tiempo\n"
            "que su referencia \"sin tráfico\"", color=INK2, fontsize=10)
    ax.set_xlabel("Retraso (min) = tiempo con tráfico − tiempo sin tráfico")
    ax.set_ylabel("Observaciones")
    ax.set_title(f"Distribución del retraso, 10 rutas, 4-27 nov (n = {len(y):,})")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.savefig(OUT / "P3_histograma_retraso.png")
    plt.close(fig)


def concordancia(d: pd.DataFrame) -> None:
    cols = {"delay_s": "Retraso Google", "mapbox_duration_s": "Duración Mapbox",
            "mapbox_congestion_mean": "Congestión Mapbox", "lluvia_mm": "Lluvia"}
    per = [g[list(cols)].corr("spearman").to_numpy() for _, g in d.groupby("route_id")]
    c = pd.DataFrame(np.nanmedian(np.stack(per), axis=0), index=cols.values(), columns=cols.values())
    n = len(c)
    mask = np.triu(np.ones((n, n), bool), k=1)
    fig, ax = plt.subplots(figsize=(6, 4.8))
    im = ax.imshow(np.ma.masked_array(c.to_numpy(), mask), cmap="Blues", vmin=0, vmax=1)
    for i in range(n):
        for j in range(i + 1):
            v = c.iat[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", color="white" if v > 0.6 else INK, fontsize=12)
    ax.set_xticks(range(n), c.columns, rotation=30, ha="right")
    ax.set_yticks(range(n), c.index)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
    cb.set_label("Spearman dentro de ruta (mediana de 10)", fontsize=10)
    cb.outline.set_visible(False)
    ax.set_title("Concordancia entre fuentes, 4-27 nov")
    fig.savefig(OUT / "P4_concordancia_fuentes.png")
    plt.close(fig)
    c.round(2).to_csv(TABLES / "poster_concordancia_spearman.csv")


# ---------------------------------------------------------------- resultados del fold 2

def mae_table(p: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    t = (p.assign(ae=p["err"].abs() / 60).groupby(by + ["model"])["ae"].mean().rename("mae_min").reset_index())
    ha = t[t["model"] == "ha"].drop(columns="model").rename(columns={"mae_min": "mae_ha"})
    t = t.merge(ha, on=by)
    t["skill_vs_ha"] = 1 - t["mae_min"] / t["mae_ha"]
    return t


def error_horizonte(p: pd.DataFrame, figsize=(8, 4.4), nombre="P5_error_por_horizonte.png", ncol=2) -> None:
    """`figsize=(16, 4.3)` da la versión ancha (mismo ancho que el mapa P9) para el póster."""
    t = mae_table(p, ["horizon_min"])
    fig, ax = plt.subplots(figsize=figsize)
    for m, label, col, ls in MODELS:
        g = t[t["model"] == m].sort_values("horizon_min")
        ax.plot(g["horizon_min"], g["mae_min"], color=col, linestyle=ls, linewidth=2.5, marker="o",
                markersize=6, label=label)
        last = g.iloc[-1]
        dy = {"persistencia": 7, "ha": -7}.get(m, 0)  # 5.6 y 5.5 quedan juntos a 60 min
        ax.annotate(f"{last['mae_min']:.1f}", (last["horizon_min"], last["mae_min"]), xytext=(7, dy),
                    textcoords="offset points", va="center", color=col, fontsize=11, fontweight="bold")
    ax.set_xticks([10, 15, 20, 30, 60])
    ax.set_xlabel("¿Con cuánta anticipación se pronostica? (minutos)")
    ax.set_ylabel("Error promedio, MAE (min)")
    ax.set_ylim(0, max(6.5, t["mae_min"].max() * 1.1))
    ax.set_title(f"Error de pronóstico por horizonte (más bajo = mejor; {TEST_TXT})")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.legend(fontsize=11, loc="upper left", ncol=ncol)
    fig.savefig(OUT / nombre)
    plt.close(fig)


def mejora(p: pd.DataFrame) -> None:
    t = mae_table(p, ["horizon_min"]).set_index(["horizon_min", "model"])
    ms = [("persistencia", "Persistencia", AQUA), ("gbm", "LightGBM", ORANGE), ("sarima", "SARIMA estacional", BLUE)]
    hs = (15, 30, 60)
    fig, axes = plt.subplots(1, 3, figsize=(11, 3), sharey=True)
    lo = min(-30, 100 * min(t.at[(h, m), "skill_vs_ha"] for h in hs for m, _, _ in ms) - 10)
    for ax, h in zip(axes, hs):
        vals = [100 * t.at[(h, m), "skill_vs_ha"] for m, _, _ in ms]
        ax.barh([lab for _, lab, _ in ms], vals, color=[c for _, _, c in ms], height=0.6)
        ax.axvline(0, color=INK, linewidth=1)
        for i, v in enumerate(vals):
            ax.text(v + (2 if v >= 0 else -2), i, f"{v:+.0f} %", va="center",
                    ha="left" if v >= 0 else "right", color=INK, fontsize=11)
        ax.set_xlim(lo, 85)
        ax.set_title(f"A {h} minutos", fontsize=13)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    axes[0].invert_yaxis()
    fig.supxlabel("% menos error que el promedio histórico (negativo = peor que la línea base)",
                  fontsize=11, color=INK2)
    fig.tight_layout()
    fig.savefig(OUT / "P6_mejora_vs_linea_base.png")
    plt.close(fig)


def error_periodo(p: pd.DataFrame) -> None:
    order = ["pico_am", "valle", "pico_pm", "resto"]
    names = {"pico_am": "Pico AM\n06:00-10:59", "valle": "Valle\n11:00-15:59", "pico_pm": "Pico PM\n16:00-18:59",
             "resto": "Resto"}
    t = mae_table(p[p["horizon_min"] == 30], ["period"])
    t = t[t["period"].isin(order)]
    fig, ax = plt.subplots(figsize=(8, 4))
    w = 0.2
    for k, (m, label, col, _) in enumerate(MODELS):
        g = t[t["model"] == m].set_index("period").reindex(order)
        x = np.arange(len(order)) + (k - 1.5) * w
        ax.bar(x, g["mae_min"], width=w, color=col, label=label)
    ax.set_xticks(range(len(order)), [names[o] for o in order])
    ax.set_ylabel("MAE a 30 min (min)")
    ax.set_title(f"Error por periodo del día, pronóstico a 30 min ({TEST_TXT})")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(0, t["mae_min"].max() * 1.32)
    ax.legend(fontsize=9, ncol=2, loc="upper center")
    fig.savefig(OUT / "P7_error_por_periodo.png")
    plt.close(fig)


def dia_ejemplo(p: pd.DataFrame, route: str = "c2_ces_salida", h: int = 30) -> None:
    g = p[(p["route_id"] == route) & (p["horizon_min"] == h)]
    # día con mayor retraso medio en la semana de prueba, sin el viernes 27 (Black Friday)
    day = (g[g["date"] < "2026-11-27"].groupby("date")["y_true"].mean().idxmax())
    g = g[g["date"] == day]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    truth = g[g["model"] == "ha"].sort_values("target_min")
    hx = lambda s: s["target_min"] / 60
    ax.plot(hx(truth), truth["y_true"] / 60, color=INK, linewidth=2.5, label="Observado (Google)")
    for m, label, col, ls in MODELS:
        if m == "persistencia":
            continue
        s = g[g["model"] == m].sort_values("target_min")
        ax.plot(hx(s), s["y_pred"] / 60, color=col, linestyle=ls, linewidth=2, label=f"{label}")
    ax.set_xticks(range(6, 22, 2), [f"{x:02d}:00" for x in range(6, 22, 2)])
    ax.set_xlabel("Hora")
    ax.set_ylabel("Retraso (min)")
    ax.set_title(f"Un día de prueba: {route_label(route)}, {pd.Timestamp(day):%a %d-%b}, "
                 f"pronóstico hecho {h} min antes".replace("Mon", "lun").replace("Tue", "mar")
                 .replace("Wed", "mié").replace("Thu", "jue").replace("Fri", "vie").replace("Nov", "nov"))
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(fontsize=10, loc="upper left")
    fig.savefig(OUT / "P8_dia_ejemplo.png")
    plt.close(fig)


# ---------------------------------------------------------------- mapa

def _deg2num(lat: float, lon: float, z: int) -> tuple[float, float]:
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def _merc(lat, lon):
    lat, lon = np.asarray(lat), np.asarray(lon)
    return np.radians(lon) * 6378137, np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)) * 6378137


def basemap(ax, lat0, lat1, lon0, lon1, z=14):
    """Pega teselas de OpenStreetMap (atenuadas a gris claro) en coordenadas Web Mercator (m)."""
    TILE_CACHE.mkdir(parents=True, exist_ok=True)
    x0, y1 = _deg2num(lat0, lon0, z)
    x1, y0 = _deg2num(lat1, lon1, z)
    xs, ys = range(int(x0), int(x1) + 1), range(int(y0), int(y1) + 1)
    size = 256
    img = Image.new("RGB", (len(xs) * size, len(ys) * size))
    with httpx.Client(headers={"User-Agent": "traffic-study-figures/1.0 (academic, one-off)"}, timeout=30) as cli:
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                f = TILE_CACHE / f"osm_{z}_{x}_{y}.png"
                if not f.exists():
                    for intento in range(4):
                        try:
                            r = cli.get(f"https://tile.openstreetmap.org/{z}/{x}/{y}.png")
                            r.raise_for_status()
                            break
                        except httpx.HTTPError:
                            if intento == 3:
                                raise
                    f.write_bytes(r.content)
                img.paste(Image.open(io.BytesIO(f.read_bytes())).convert("RGB"), (i * size, j * size))
    # gris claro: el color queda para las rutas
    g = np.asarray(img.convert("L"), dtype=float) / 255
    g = 0.62 + 0.38 * g
    n = 2 ** z
    E = 2 * np.pi * 6378137

    def tile_to_m(tx, ty):
        return tx / n * E - E / 2, E / 2 - ty / n * E

    left, top = tile_to_m(xs[0], ys[0])
    right, bottom = tile_to_m(xs[-1] + 1, ys[-1] + 1)
    ax.imshow(g, cmap="gray", vmin=0, vmax=1, extent=(left, right, bottom, top), zorder=0,
              interpolation="lanczos")


def _offset(x: np.ndarray, y: np.ndarray, d: float) -> tuple[np.ndarray, np.ndarray]:
    """Desplaza la línea d metros a la derecha del sentido de viaje (se maneja por la derecha)."""
    dx, dy = np.gradient(x), np.gradient(y)
    L = np.hypot(dx, dy)
    L[L == 0] = 1
    return x + d * dy / L, y - d * dx / L


def _tabla_mapa(p: pd.DataFrame, h: int, model: str) -> pd.DataFrame:
    t = mae_table(p[p["horizon_min"] == h], ["route_id"]).pivot(index="route_id", columns="model",
                                                                    values="mae_min")
    t["skill"] = 1 - t[model] / t["ha"]
    t.round(3).to_csv(TABLES / f"poster_mapa_ruta_h{h}.csv")
    return t


def _extension_mapa(routes: list[dict]) -> tuple[float, float, float, float]:
    pts = np.concatenate([np.array(r["supporting_points"]) for r in routes])
    pad = 0.012
    return (pts[:, 0].min() - pad, pts[:, 0].max() + pad,
            pts[:, 1].min() - pad * 1.6, pts[:, 1].max() + pad * 1.6)


def _dibuja_mapa(fig, ax, routes: list[dict], t: pd.DataFrame, h: int, cbar_rect: list[float],
                 lateral: bool = False, k: float = 1.0, etiquetas: dict | None = None) -> None:
    """Mapa base + rutas coloreadas por la mejora de SARIMA frente al promedio histórico + barra de color.

    `k` escala letras, grosores y marcas (k > 1 para que se lea en el póster impreso).
    """
    lat0, lat1, lon0, lon1 = _extension_mapa(routes)
    basemap(ax, lat0, lat1, lon0, lon1)
    xa, ya = _merc([lat0, lat1], [lon0, lon1])
    ax.set_xlim(xa[0], xa[1])
    ax.set_ylim(ya[0], ya[1])
    ax.set_axis_off()

    cmap = LinearSegmentedColormap.from_list("sk", ["#b9a3ea", "#9475d8", "#7b5cc4", "#4b2a8f", "#1d1250"])
    lo_, hi_ = np.floor(t["skill"].min() * 20) / 20, np.ceil(t["skill"].max() * 20) / 20
    norm = Normalize(vmin=lo_, vmax=hi_)
    halo = [pe.Stroke(linewidth=7.5 * k, foreground="white"), pe.Normal()]
    for r in routes:
        a = np.array(r["supporting_points"])
        x, y = _merc(a[:, 0], a[:, 1])
        x, y = _offset(x, y, 170)
        sk = t.at[r["route_id"], "skill"]
        ax.plot(x, y, color=cmap(norm(sk)), linewidth=4.5 * k, solid_capstyle="round", path_effects=halo, zorder=3)
        # flecha de sentido a 3/4 del trazo
        i = int(len(x) * 0.72)
        ax.annotate("", xy=(x[i + 1], y[i + 1]), xytext=(x[i - 1], y[i - 1]),
                    arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 0, "mutation_scale": 16 * k}, zorder=4)
    # nombre del corredor en el punto medio del trazo de entrada
    label_pos = {"c1_roosevelt": (-20, 40), "c2_ces": (55, -10), "c3_aguilar_batres": (-150, -20),
                 "c4_petapa": (40, -40), "c5_ca9_norte": (40, 20)} | (etiquetas or {})
    for r in routes:
        if r["direction"] != "entrada":
            continue
        a = np.array(r["supporting_points"])
        x, y = _merc(a[:, 0], a[:, 1])
        i = len(x) // 2
        c = r["corridor_id"]
        ax.annotate(CORR[c], (x[i], y[i]), xytext=(label_pos[c][0] * k, label_pos[c][1] * k),
                    textcoords="offset points", fontsize=13 * k,
                    fontweight="bold", color=INK, zorder=5,
                    path_effects=[pe.withStroke(linewidth=4 * k, foreground="white")],
                    arrowprops={"arrowstyle": "-", "color": INK2, "lw": 0.8 * k})
    # Centro (El Trébol / Obelisco aprox.) como referencia
    for name, lat, lon in (("El Trébol", 14.6155, -90.5340), ("Obelisco", 14.5968, -90.5121)):
        mx, my = _merc(lat, lon)
        ax.plot(mx, my, "o", color=INK, markersize=6 * k, zorder=6, markeredgecolor="white")
        ax.annotate(name, (mx, my), xytext=(6 * k, -12 * k), textcoords="offset points", fontsize=14 * k,
                    color=INK, zorder=6, path_effects=[pe.withStroke(linewidth=3 * k, foreground="white")])
    ax.text(0.01, 0.01, "Mapa base © OpenStreetMap contributors", transform=ax.transAxes,
            fontsize=8 * k, color=INK2)
    cax = fig.add_axes(cbar_rect)
    tk = np.arange(lo_, hi_ + 1e-9, 0.05)
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    if lateral:  # barra vertical a la derecha del mapa, con el texto arriba y la nota debajo
        cb = fig.colorbar(sm, cax=cax, orientation="vertical")
        cb.set_ticks(tk, labels=[f"{100 * v:.0f} %" for v in tk], fontsize=13 * k)
        cb.outline.set_visible(False)
        cax.text(0.0, 1.04, "Menos error que el\npromedio histórico\n(SARIMA, a " + f"{h} min)", transform=cax.transAxes,
                 fontsize=13 * k, color=INK, fontweight="bold", va="bottom", ha="left")
        cax.text(0.0, -0.05, "Dos líneas por corredor:\nuna por sentido, a la\nderecha de la dirección\nde viaje; la flecha\n"
                 "indica el sentido.", transform=cax.transAxes, fontsize=14 * k, color=INK, va="top", ha="left")
        return
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks(tk, labels=[f"{100 * v:.0f} %" for v in tk])
    cb.outline.set_visible(False)
    cax.set_title(f"SARIMA: % menos error que el promedio histórico, a {h} min", fontsize=10, color=INK2,
                  loc="left")
    cax.text(1.12, 0.5, "Cada corredor tiene dos líneas (una por sentido, a la derecha\n"
             "de la dirección de viaje); la flecha indica el sentido.", transform=cax.transAxes,
             fontsize=10, color=INK2, va="center")


def _dibuja_error_ruta(bx, t: pd.DataFrame, h: int, model: str, legend_kw: dict, fs: int = 11) -> None:
    """MAE por ruta para HA, LightGBM y SARIMA (puntos unidos), con el % de mejora de SARIMA."""
    order = list(t.sort_values(model).index)[::-1]
    ys_ = np.arange(len(order))
    for m, label, col, _ in MODELS:
        if m == "persistencia":
            continue
        bx.scatter(t.loc[order, m], ys_, color=col, s=70 if m != "ha" else 55, zorder=3, label=label,
                   marker="o" if m != "ha" else "D")
    for i, rid in enumerate(order):
        bx.plot([t.at[rid, model], t.at[rid, "ha"]], [i, i], color=GRID, linewidth=3, zorder=1)
        bx.text(t.at[rid, "ha"] + 0.25, i, f"−{100 * t.at[rid, 'skill']:.0f} %", va="center", fontsize=fs,
                color=INK, fontweight="bold")
    bx.set_yticks(ys_, [route_label(r) for r in order])
    bx.tick_params(axis="y", length=0)
    bx.set_xlim(0, t[["ha", "gbm", model]].to_numpy().max() * 1.25)
    bx.grid(axis="x", color=GRID, linewidth=0.8)
    bx.set_axisbelow(True)
    bx.set_xlabel(f"Error promedio a {h} min, MAE (min)")
    bx.legend(**legend_kw)


def mapa(p: pd.DataFrame, h: int = 30, model: str = "sarima") -> None:
    """P9: mapa y error por ruta en una sola figura."""
    routes = json.loads((ROOT / "config" / "corridors.json").read_text())["routes"]
    t = _tabla_mapa(p, h, model)
    fig = plt.figure(figsize=(16, 9.5))
    ax = fig.add_axes([0.0, 0.11, 0.56, 0.83])
    _dibuja_mapa(fig, ax, routes, t, h, [0.03, 0.065, 0.24, 0.018])
    bx = fig.add_axes([0.72, 0.11, 0.27, 0.80])
    _dibuja_error_ruta(bx, t, h, model, {"loc": "upper center", "bbox_to_anchor": (0.4, -0.08),
                                         "fontsize": 10, "ncol": 1})
    bx.set_title(f"Error por ruta ({TEST_TXT})", fontsize=13)
    fig.suptitle(f"Las 10 rutas del estudio y qué tan bien se pronostica el retraso en cada una "
                 f"(horizonte de {h} min)", x=0.01, y=0.99, ha="left", fontsize=16, fontweight="bold")
    fig.savefig(OUT / f"P9_mapa_rutas_h{h}.png")
    plt.close(fig)


def mapa_separado(p: pd.DataFrame, h: int = 30, model: str = "sarima") -> None:
    """P9 en dos figuras para el póster final (R4-A): P9m (solo el mapa) y P9e (error por ruta).

    Tamaños pensados para la columna central del póster de 48 × 36 in (~1,200 px a 96 px/in): con la
    figura de ~9 in de ancho, 1 pt de la figura se imprime como ~1.4 pt.
    """
    routes = json.loads((ROOT / "config" / "corridors.json").read_text())["routes"]
    t = _tabla_mapa(p, h, model)

    # mapa apaisado: el recuadro del mapa conserva su proporción y la escala de color va a la derecha
    lat0, lat1, lon0, lon1 = _extension_mapa(routes)
    xa, ya = _merc([lat0, lat1], [lon0, lon1])
    ratio = (ya[1] - ya[0]) / (xa[1] - xa[0])
    hm, side, top = 6.6, 3.0, 0.55
    wm = hm / ratio
    W, H = wm + side, hm + top
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0.0, 0.0, wm / W, hm / H])
    _dibuja_mapa(fig, ax, routes, t, h, [(wm + 0.45) / W, 0.30, 0.3 / W, 0.40], lateral=True, k=1.3,
                 etiquetas={"c2_ces": (-10, -62), "c5_ca9_norte": (-150, 26)})
    fig.suptitle(f"Las 10 rutas: cuánto mejora el pronóstico a {h} min", x=0.005, y=0.995,
                 ha="left", va="top", fontsize=19, fontweight="bold")
    fig.savefig(OUT / f"P9m_mapa_solo_h{h}.png")
    plt.close(fig)

    # error por ruta: ocupa el espacio bajo el mapa (~1,200 × 1,050 px en el póster)
    with plt.rc_context({"font.size": 14, "axes.titlesize": 16}):
        fig, bx = plt.subplots(figsize=(7.2, 6.4))
        _dibuja_error_ruta(bx, t, h, model, {"loc": "upper center", "bbox_to_anchor": (0.42, -0.13),
                                             "fontsize": 14, "ncol": 2, "frameon": False}, fs=14)
        bx.set_title(f"Error por ruta a {h} min (más bajo = mejor)")
        fig.savefig(OUT / f"P9e_error_por_ruta_h{h}.png")
        plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(ROOT / "data" / "processed" / "dataset_modelo.parquet")
    d = d[d["date"] <= CORTE]  # corte de datos del póster (D-25); el dataset sigue creciendo después
    p = pd.read_parquet(PRED)
    heatmap(d)
    perfiles(d)
    perfiles_individuales(d)
    perfiles_individuales(d, figsize=(5.0, 2.55), sufijo="_poster", fs=13)
    histograma(d)
    concordancia(d)
    error_horizonte(p)
    error_horizonte(p, figsize=(16, 4.3), nombre="P5_error_por_horizonte_ancho.png", ncol=4)
    mejora(p)
    error_periodo(p)
    dia_ejemplo(p)
    for h in (15, 30, 60):
        mapa(p, h)
    mapa_separado(p, 30)
    print("Figuras en", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
