"""Método de costo v1 (F3 tarea 3; plan maestro sección 6; parámetros en `config/cost_params.yaml`).

El costo es **por tramo de corredor** (D-08), con 1 persona por vehículo (P15). Fórmulas (plan 6.1):

    H        = max(0, D̂_min) / 60                         horas perdidas por viaje
    H_día    = H(entrada, s_mañana) + H(salida, s_tarde)
    H_mes    = H_día × N_días
    VTT      = φ × w                                       Q/h
    C_tiempo = H × VTT / ocupación
    C_comb   = H × q_ralentí × P_galón                     método A (principal)
    C_total  = C_tiempo + C_comb

El retraso negativo (ruta más rápida que el flujo libre de Google) se trunca en 0 (D-20).
Escenarios del valor del tiempo: 2 bases salariales × 3 fracciones (tabla T8, plan 6.2).
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
PARAMS_PATH = ROOT / "config/cost_params.yaml"
BASES_SALARIALES = {
    "minimo": "salario mínimo CE1 + bonificación",
    "enei": "ingreso promedio ENEI urbano metropolitano",
}


@dataclass(frozen=True)
class CostParams:
    salario_hora: float          # w, Q/h
    fraccion: float              # φ
    consumo_gal_h: float         # q_ralentí
    precio_galon: float          # P_galón, Q
    dias_mes: int = 21           # N_días
    ocupacion: float = 1.0       # personas por vehículo (P15)
    salario_mensual: float | None = None  # para expresar el costo como % del salario
    base: str = ""

    @property
    def vtt(self) -> float:
        return self.fraccion * self.salario_hora

    def con(self, **kw) -> CostParams:
        return replace(self, **kw)


def load_yaml(path: Path = PARAMS_PATH) -> dict:
    return yaml.safe_load(Path(path).read_text())


def salario_mensual(cfg: dict, base: str) -> float:
    s = cfg["salario"]
    if base == "minimo":
        return float(s["minimo_ce1_no_agricola"]["mensual_total_q"])
    if base == "enei":
        return float(s["ingreso_promedio_urbano_metropolitano"]["mensual_q"])
    raise ValueError(f"base salarial desconocida: {base} (opciones: {list(BASES_SALARIALES)})")


def params_from_yaml(cfg: dict | None = None, base: str = "minimo", fraccion: float | None = None) -> CostParams:
    """Parámetros del escenario base (o de la base salarial y fracción indicadas)."""
    cfg = cfg or load_yaml()
    mensual = salario_mensual(cfg, base)
    horas = float(cfg["salario"]["horas_trabajadas_mes"]["valor"])
    comb, viaje = cfg["combustible"], cfg["viaje"]
    return CostParams(
        salario_hora=mensual / horas,
        fraccion=float(cfg["valor_del_tiempo"]["fraccion"]["base"] if fraccion is None else fraccion),
        consumo_gal_h=float(comb["consumo_congestion_gal_h"]["base"]),
        precio_galon=float(comb["precio_galon_q"]["base"]),
        dias_mes=int(viaje["dias_habiles_mes"]["base"]),
        ocupacion=float(viaje["ocupacion_personas_vehiculo"]),
        salario_mensual=mensual,
        base=base,
    )


def escenarios(cfg: dict | None = None) -> list[CostParams]:
    """Matriz 2 × 3: base salarial × fracción del valor del tiempo (plan 6.2)."""
    cfg = cfg or load_yaml()
    fr = cfg["valor_del_tiempo"]["fraccion"]["valores"]
    return [params_from_yaml(cfg, b, f) for b, f in itertools.product(BASES_SALARIALES, fr)]


def horas_perdidas(retraso_min):
    """H = max(0, D̂) / 60. Acepta escalares o arreglos; NaN se conserva."""
    d = np.asarray(retraso_min, dtype=float)
    h = np.where(np.isnan(d), np.nan, np.maximum(d, 0.0)) / 60.0
    return h if h.ndim else float(h)


def costo_horas(horas, p: CostParams) -> dict:
    """Costo de tiempo, de combustible (método A) y total para H horas perdidas."""
    h = np.asarray(horas, dtype=float)
    c_t = h * p.vtt / p.ocupacion
    c_f = h * p.consumo_gal_h * p.precio_galon
    total = c_t + c_f
    with np.errstate(invalid="ignore", divide="ignore"):
        share = np.where(total > 0, c_t / total, np.nan)
    out = {"horas": h, "c_tiempo": c_t, "c_combustible": c_f, "c_total": total, "prop_tiempo": share}
    return {k: (v if np.ndim(v) else float(v)) for k, v in out.items()}


def costo_viaje(retraso_min, p: CostParams) -> dict:
    return costo_horas(horas_perdidas(retraso_min), p)


def costo_dia(retraso_entrada_min, retraso_salida_min, p: CostParams) -> dict:
    """Trabajador típico: un viaje de entrada en la mañana y uno de salida en la tarde por el mismo corredor."""
    return costo_horas(horas_perdidas(retraso_entrada_min) + horas_perdidas(retraso_salida_min), p)


def costo_mes(retraso_entrada_min, retraso_salida_min, p: CostParams) -> dict:
    out = costo_horas((horas_perdidas(retraso_entrada_min) + horas_perdidas(retraso_salida_min)) * p.dias_mes, p)
    if p.salario_mensual:
        out["pct_salario"] = out["c_total"] / p.salario_mensual * 100
    return out


def tabla_trabajador(perfil: pd.DataFrame, p: CostParams, hora_entrada: str = "07:00",
                     hora_salida: str = "17:30") -> pd.DataFrame:
    """Costo por viaje, día y mes de un trabajador de referencia en cada corredor.

    `perfil`: columnas corridor_id, direction ('entrada'/'salida'), hhmm ('HH:MM') y retraso_min
    (retraso predicho o típico de la franja de salida).
    """
    idx = perfil.set_index(["corridor_id", "direction", "hhmm"])["retraso_min"]
    rows = []
    for c in sorted(perfil["corridor_id"].unique()):
        d_in = idx.get((c, "entrada", hora_entrada), np.nan)
        d_out = idx.get((c, "salida", hora_salida), np.nan)
        dia, mes = costo_dia(d_in, d_out, p), costo_mes(d_in, d_out, p)
        rows.append({
            "corridor_id": c, "retraso_entrada_min": d_in, "retraso_salida_min": d_out,
            "horas_dia": dia["horas"], "costo_dia_q": dia["c_total"], "horas_mes": mes["horas"],
            "costo_tiempo_mes_q": mes["c_tiempo"], "costo_combustible_mes_q": mes["c_combustible"],
            "costo_mes_q": mes["c_total"], "prop_tiempo": mes["prop_tiempo"], "pct_salario": mes.get("pct_salario"),
            "base": p.base, "fraccion": p.fraccion,
        })
    return pd.DataFrame(rows)
