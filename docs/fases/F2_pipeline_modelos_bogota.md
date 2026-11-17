# F2 — Pipeline de modelos con Bogotá (lun 9 – mié 18 nov)

**Objetivo:** construir y probar de punta a punta los tres modelos, la validación cronológica y las métricas usando Bogotá (o METR-LA), para que con los datos de Guatemala solo haya que "darle play".
**Depende de:** F0 (datos de Bogotá listos). En paralelo con F1.
**Datasets de práctica (D-11):** Bogotá Bitcarrier (15 min, realista, huecos reales) y PEMS-BAY (10 min / 96 franjas, gemelo estructural de Guatemala). **Parametrizar `freq` y `season_length`**: el mismo código debe correr con 15 min (Bogotá; horizontes 15/30/60) y 10 min (PEMS-BAY y Guatemala; horizontes 10/15/20/30/60). Paneles listos: `data/external/bogota/panel.parquet` y `data/external/pems_bay/panel.parquet` (esquema común, D-13). PEMS-BAY no tiene huecos (viene imputado): los huecos se prueban con Bogotá.
**Plan maestro:** secciones 4.1–4.7 y 5; promesas P4–P8.

## Tareas

1. [x] **`analysis/splits.py`:** folds semanales con ventana creciente (expanding window). Solo se evalúan orígenes cuyo `t + h` cae en el mismo día.
2. [x] **`analysis/models/baseline.py`:** promedio histórico — HA-principal (ruta × dow × hora, lo prometido), HA-franja (ruta × dow × franja de 10 min), HA-pool (ruta × franja). Referencias auxiliares: persistencia y naive estacional.
3. [x] **`analysis/models/sarima.py`:** un modelo por ruta, SARIMA(1,0,1)(0,1,1)₉₆ sobre D1, con huecos como NaN (Kalman). Pronóstico de 1–6 pasos desde cada origen sin reestimar dentro de la semana de prueba.
   - **Medir el tiempo de ajuste.** Si es > 5 min por ruta o no converge → fallback: SARIMAX con términos de Fourier de periodo 96 (K = 4–8) + dummies de dow. **Decidir el lun 16-nov.** Evidencia (5-nov, PEMS-BAY, s=96, 13 días): ajuste ≤ 48 s por ruta, 10/10 convergen → se mantiene SARIMA estacional (D-14). `sarima_fourier` queda implementado como respaldo.
4. [x] **`analysis/models/gbm.py`:** LightGBM global (10 rutas, `route_id` categórica), directo por horizonte (10, 15, 20, 30, 60 min). Features: lags t…t−6, diferencias, medias móviles, lag 96 y 480, perfil HA de la franja objetivo, calendario, lluvia, sentido opuesto y otros corredores; variables de Mapbox (tiempo típico, congestión) solo con información ≤ t.
5. [x] **`analysis/evaluate.py`:** RMSE y MAE por modelo × horizonte × corredor × sentido × periodo; skill vs. HA; intervalos por bootstrap por bloques de día.
6. [x] **`scripts/run_backtest.py --dataset bogota|pems_bay|guatemala --fold N`.**
7. [x] **`notebooks/03_bogota_pipeline.ipynb`:** curva de aprendizaje entrenando con 1, 2 y 3 semanas (anticipa si HA-franja es viable con pocos datos).
8. [x] **Pruebas:** `tests/test_splits_no_leakage.py` (max(train) < min(test); features solo con información ≤ t).

## Entregables

- [x] Módulos `splits.py`, `baseline.py`, `sarima.py`, `gbm.py`, `evaluate.py` y `scripts/run_backtest.py`.
- [x] Backtest completo en Bogotá y PEMS-BAY: tabla de métricas de los 3 modelos. El tiempo de ajuste de SARIMA(s=96) se mide en PEMS-BAY.
- [x] Notebook 03 (solo para el **Anexo B**; nunca en resultados).
- [x] Decisión SARIMA vs. fallback registrada en `docs/decisiones.md` (16-nov): D-23, SARIMA estacional.
- [x] Pruebas de no fuga pasando (`tests/test_splits_no_leakage.py`, 16 pruebas en total).

## Cómo correrlo

```
uv run python scripts/run_backtest.py --dataset bogota            # folds 1 y 2, todos los modelos
uv run python scripts/run_backtest.py --dataset pems_bay --models ha persistencia sarima gbm
uv run python scripts/run_backtest.py --dataset guatemala --fold 1  # F3 (requiere data/processed/panel.parquet de F1)
```
Salidas en `data/backtests/<dataset>/<etiqueta>/` (predicciones, métricas con IC bootstrap, `run_info.json`).

## Criterio de "hecho"

`run_backtest.py --dataset bogota` corre sin errores, produce métricas para los 3 modelos y los 5 horizontes, y las pruebas de no fuga pasan. Ningún resultado de Bogotá aparece fuera del Anexo B.
