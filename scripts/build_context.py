"""Genera context/calendario.csv y context/lluvia_horaria.parquet (F1, tarea 2; P16).

La lluvia se descarga completa desde el 4-nov hasta `--end` (por defecto, hoy; sin horas futuras) y se
sobrescribe: así los días recientes se actualizan cuando ERA5 los publica (~6 días de rezago).
Nota: la grilla del pronóstico es de ~9 km; C3 y C4 caen en la misma celda.

Uso: uv run --group analysis python scripts/build_context.py [--end YYYY-MM-DD] [--no-rain]
"""

import argparse

import pandas as pd

from traffic_gt.analysis.context import (
    CAL_OUT,
    PERIOD,
    RAIN_OUT,
    ROOT,
    TZ,
    build_calendar,
    build_rain,
    rain_summary,
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--end", default=pd.Timestamp.now(tz=TZ).strftime("%Y-%m-%d"))
    ap.add_argument("--no-rain", action="store_true")
    a = ap.parse_args()

    cal = build_calendar()
    cal.to_csv(CAL_OUT, index=False)
    print(f"{len(cal)} días hábiles {PERIOD[0]} → {PERIOD[1]} | {CAL_OUT.relative_to(ROOT)}")
    print("  días de pago:", ", ".join(cal.loc[cal["dia_pago"] == 1, "fecha"]))
    print("  Black Friday:", ", ".join(cal.loc[cal["black_friday"] == 1, "fecha"]),
          "| feriados:", int(cal["feriado"].sum()))

    if a.no_rain:
        return
    end = min(pd.Timestamp(a.end), pd.Timestamp(PERIOD[1])).strftime("%Y-%m-%d")
    rain = build_rain(PERIOD[0], end)
    rain = rain[rain["hour_local"] <= pd.Timestamp.now(tz=TZ)]  # sin horas futuras (serían pronóstico)
    rain.to_parquet(RAIN_OUT, index=False)
    print(f"\n{len(rain):,} horas × corredor ({PERIOD[0]} → {end}) | {RAIN_OUT.relative_to(ROOT)}")
    pts = rain.drop_duplicates("corridor_id")[["corridor_id", "lat", "lon", "grid_lat", "grid_lon"]]
    print(pts.to_string(index=False))
    print("\nLluvia lun-vie 05:00-21:00 (Historical Forecast; corr = contra ERA5 donde ya hay dato):")
    print(rain_summary(rain).to_string())


if __name__ == "__main__":
    main()
