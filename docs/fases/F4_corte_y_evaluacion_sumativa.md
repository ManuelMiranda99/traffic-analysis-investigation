# F4 — Corte y evaluación sumativa (vie 27 – dom 29 nov)

**Objetivo:** cerrar el conjunto de datos y obtener los resultados predictivos finales con la configuración congelada.
**Depende de:** F3 (tag `config-frozen`).
**Plan maestro:** secciones 4.6, 4.7; promesas P1, P8, P9, P10, P11, P17.

## Tareas

1. [x] **Corte** (vie 27-nov después de las 20:50): `./scripts/sync_data.sh` y `panel.parquet` final.
2. [x] **Fold 2 (sumativo principal):** entrenar 4–20 nov, probar 23–27 nov, sin cambiar la configuración.
3. [ ] Métricas por modelo × horizonte (10/15/20/30/60 min; 15 min por interpolación, D-07), por corredor × sentido, por periodo y por día de la semana; skill vs. HA; intervalos por bootstrap.
4. [x] Reportar métricas **con y sin** el 27-nov (Black Friday).
5. [ ] Análisis de errores grandes: los 20 residuos más grandes por modelo cruzados con `context/eventos_atipicos.csv` y días de pago.
6. [ ] Opcional (anexo): Diebold-Mariano, redactado como medida descriptiva, sin H₀/H₁.
7. [ ] Sección de asociación (alcance correlacional) **sin lenguaje causal**: medianas por dow y franja, día de pago, Black Friday.
8. [ ] Regenerar figuras del análisis exploratorio con el corte final.
9. [ ] **Parámetros de costo (D-12, D-13):** reemplazar el precio del galón por el promedio de los precios de referencia MEM del 4 al 27-nov. Si hay tiempo, confirmar el salario mínimo (Diario de Centro América) y la ENEI (INE); si no, se quedan los valores provisionales y se declaran como fuente secundaria en el Anexo D. Cambiar `estado: provisional` en `config/cost_params.yaml`.

## Entregables

- [x] `data/processed/panel.parquet` final.
- [ ] `notebooks/04_modelos_backtest.ipynb` y `notebooks/05_resultados_error.ipynb`.
- [ ] Tablas **T5** (modelo × horizonte), **T6** (corredor × sentido), **T7** (periodo, skill vs. HA) en `reports/tables/`.
- [ ] Figuras **F6** (degradación por horizonte), **F7** (error por periodo × corredor), **F8** (ejemplo de un día) en `reports/figures/`.

## Criterio de "hecho"

Las métricas prometidas (RMSE y MAE a 15, 30 y 60 min) están presentes para los 3 modelos y las 10 rutas, con la nota metodológica de los 15 minutos.
