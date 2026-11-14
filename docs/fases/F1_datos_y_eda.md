# F1 — Datos y análisis exploratorio (lun 9 – vie 13 nov)

**Objetivo:** convertir los datos crudos en una tabla limpia y completa (malla de franjas), agregar el contexto y hacer el primer análisis descriptivo. Al final se **congela la definición del retraso**.
**Depende de:** F0 (bitácoras). Se trabaja en paralelo con F2.
**Plan maestro:** secciones 3.1, 3.2, 3.3 y promesas P1, P10, P16, P24.

## Tareas

1. [x] **`src/traffic_gt/analysis/dataset.py`:** *(hecho 6-nov; `python -m traffic_gt.analysis.dataset`, también al final de `sync_data.sh`. Motivo extra `antes_del_inicio`. Pendiente: umbral de `qc_outlier`, ver ESTADO)* malla completa días hábiles × 96 franjas × 10 rutas × proveedor, con NaN explícitos y `qc_missing_reason` (`job_no_corrio`, `request_failed`). **Debe cumplir el esquema común** (`traffic_gt.analysis.panel`: `PANEL_COLUMNS`, `slot_grid`, `validate_panel`; D-13), con columnas extra para proveedor y banderas de QC.
   - Banderas: `qc_route_drift` (distancia > 3 % de la mediana), `qc_outlier` (duración > 3× flujo libre o > p99.5), puntualidad (> 3 min de atraso).
   - Variables de retraso: **D1** `duration_s − static_duration_s` (principal, Google); **D2** `duration_s − p05` (calculado solo con entrenamiento); **D3** Google contra flujo libre de TomTom; **TTI** `duration_s / static_duration_s`. Mapbox: `duration_s − typical_duration_s`.
2. [x] **`src/traffic_gt/analysis/context.py` + `scripts/build_context.py`:** *(hecho 6-nov; lluvia con celda más cercana y ERA5 (`models=era5`, ~6 días de rezago) como contraste; C3 y C4 comparten celda; volver a correr para actualizar la lluvia)* `context/calendario.csv` (dow, día de pago, Black Friday, feriado = 0, vacaciones escolares = 1) y `context/lluvia_horaria.parquet` (Open-Meteo, 5 puntos, uno por corredor).
3. [x] **`notebooks/01_qc_recoleccion.ipynb`:** *(hecho 6-nov con 2 días; re-ejecutar con `jupyter nbconvert --execute --inplace` al tener más datos; incluye distancia de TomTom/Mapbox contra Google y T2/T3)* completitud por día (figura F4), duplicados, deriva de ruta, outliers, estabilidad de `static_duration_s` (CV < 3 %).
4. [x] **`notebooks/02_eda_retraso.ipynb`:** *(hecho 9-nov con 3 días; regenerar con el corte; añade T4 y T5)* heatmap ruta × franja (F2), perfiles diarios con banda p10–p90 (F3), % de franjas con retraso ≥ 5/10 min.
5. [x] **Congelar** (13-nov; D-20 y D-21): definición del retraso (D1) y periodos pico AM / valle / pico PM / resto, a partir de los datos. Registrar en `docs/decisiones.md`.

## Entregables

- [x] `data/processed/panel.parquet` (v1) generado por `dataset.py`.
- [x] `context/calendario.csv`, `context/lluvia_horaria.parquet`.
- [x] Notebooks 01 y 02 con figuras F2, F3 y F4 guardadas en `reports/figures/`. *(9-nov, con 3 días; regenerar con el corte)*
- [x] Tabla T2 (calidad) y T3 (contexto) en `reports/tables/`. *(v1, 6-nov)*
- [x] Prueba `tests/test_slot_grid.py`.
- [x] Decisiones D-retraso (D-20) y D-periodos (D-21) en `docs/decisiones.md`.

## Criterio de "hecho"

Completitud ≥ 98 % de celdas, cero duplicados, cada hueco explicado, y definición del retraso y de los periodos congelada el viernes 13-nov.
