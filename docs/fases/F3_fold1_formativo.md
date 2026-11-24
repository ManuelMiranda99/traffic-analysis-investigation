# F3 — Fold 1: evaluación formativa (sáb 21 – mar 24 nov)

**Objetivo:** correr los modelos por primera vez con datos de Guatemala, elegir configuraciones y aplicar una primera versión del método de costo. Al final se **congela la configuración**.
**Depende de:** F1 (panel y retraso congelado) y F2 (pipeline probado).
**Plan maestro:** secciones 4.6 y 6; promesas P12, P15 y P20 (FEDS: ciclo formativo).

## Tareas

1. [x] **Fold 1:** entrenar 4–13 nov, probar 16–20 nov (`run_backtest.py --dataset guatemala --fold 1`). Incluye `reg_lineal` y `reg_lightgbm` como referencias (D-22).
2. [x] Con el fold 1, y **solo** con él, elegir:
   - HA oficial (recomendado: HA-principal por ser lo prometido).
   - Orden de SARIMA (grilla pequeña por AIC) o el fallback.
   - Hiperparámetros de LightGBM (8–12 combinaciones) y si el objetivo es el retraso directo o el residuo vs. HA.
2b. [x] **Variable `evento_programado` (D-18)** en `features.py` (desde `context/eventos_atipicos.csv`: `cierre_obra` y `evento_masivo`) y bandera de evento en `evaluate.py` para métricas con y sin franjas con evento. Hacerlo antes del fold 1; LightGBM se reporta con y sin la variable. *Hecho 16-nov:* `evento_prog_t` en `features.py`, modelo `gbm_sin_eventos`, columnas `con_evento`/`bitacora_revisada` en `forecast_table` y `metrics_evento.csv` (solo días con bitácora revisada) en `run_backtest.py`; 3 pruebas nuevas.
3. [x] **`analysis/cost.py` v1** con `config/cost_params.yaml`: horas perdidas por viaje, día y mes; costo de tiempo y de combustible **por tramo de corredor** (D-08); supuesto de 1 persona por vehículo.
4. [x] Prueba `tests/test_cost_formula.py` con un caso calculado a mano.
5. [x] Redactar la metodología del informe al ~70 %. *Hecho 24-nov:* secciones 4.6–4.13 redactadas; quedan TODO de F4–F6 (completitud y cifras finales al corte, precio promedio del combustible, método B, costo total de la recolección).
6. [x] **Congelar la configuración** (mar 24-nov): commit con tag `config-frozen` y registro en `docs/decisiones.md`.

## Entregables

- [x] Resultados del fold 1 (tabla preliminar de métricas) en `reports/tables/fold1_*.csv`.
- [x] `analysis/cost.py` v1 + prueba unitaria.
- [x] Tag de git `config-frozen`.
- [x] Decisiones de configuración en `docs/decisiones.md`.

## Criterio de "hecho"

Configuración congelada **antes** de mirar los datos del fold 2 (23–27 nov). Eso es lo que hace válida la evaluación sumativa.
