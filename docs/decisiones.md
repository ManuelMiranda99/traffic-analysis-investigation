# Registro de decisiones

> Cada decisión metodológica u operativa, con fecha y motivo. Sirve para la sección de métodos y limitaciones del informe.
> Formato: **D-XX (fecha) — decisión.** Motivo. Consecuencia.

**D-01 (2026-11-04) — Fuente principal: Google Routes API (`TRAFFIC_AWARE`).** Es la única con tráfico en vivo fuerte en Guatemala y es la fuente prometida en A2/A3. Costo estimado ~USD 125–160 en total.

**D-02 (2026-11-04) — 5 corredores × 2 sentidos (10 rutas), fijados con 3 puntos intermedios con rumbo.** Sin fijarlos, Google desviaba algunas salidas (CES por Muxbal; Petapa por Atanasio Tzul). La geometría (`config/corridors.json`) **no se regenera** durante la recolección.

**D-03 (2026-11-04) — Recolección cada 10 min, lun-vie 05:00-20:50 (96 franjas/día). No se modifica.** Decisión del equipo; recolectar cada 5 min duplicaría el costo y rompería la serie.

**D-04 (2026-11-04) — TomTom se conserva solo como flujo libre independiente.** No tiene tráfico en tiempo real en Guatemala (documentación oficial + prueba: retraso siempre 0). Sirve para contrastar el `static_duration_s` de Google.

**D-05 (2026-11-04) — HERE descartado.** Sin tráfico en Guatemala (duración = base = típica; Traffic Flow/Incidents v7 vacíos).

**D-06 (2026-11-04) — Mapbox `driving-traffic` incorporado desde 2026-11-04 20:30** *(corregido el 6-nov: decía 20:50; la primera consulta en los datos es de las 20:30)*. Tiene datos de congestión en Guatemala (40–97 % de segmentos con dato), pero ve menos congestión que Google y no expone flujo libre. Uso: concordancia entre fuentes y features adicionales (tiempo típico, congestión por segmento). Serie más corta que Google por un día.

**D-07 (2026-11-04) — Horizonte de 15 min por interpolación.** Como la serie es cada 10 min, se reportan horizontes nativos 10/20/30/60 min y el de 15 min se define como el promedio del retraso observado a +10 y +20 min (y la media de los pronósticos a 1 y 2 pasos para SARIMA). Se declara como desviación metodológica menor.

**D-08 (2026-11-04) — Costo "por tramo de corredor".** Los corredores miden 6–13 km y no se puede determinar el origen/destino real de las personas; el costo se reporta por tramo, no por viaje completo al trabajo.

**D-09 (2026-11-04) — Trabajo individual.** Manuel ejecuta todas las fases; se elimina el reparto por roles del plan maestro (sección 10).

**D-10 (2026-11-04) — Control de gasto.** Cuota diaria de Routes API = 1,100 solicitudes (Route Matrix = 0) y alerta por correo ante errores del recolector. Presupuesto con alertas en la cuenta de facturación del compañero: confirmado por Manuel (no verificable desde su usuario porque no tiene acceso a esa cuenta de facturación).

**D-11 (2026-11-04) — Datos de práctica: Bogotá "Velocidades Bitcarrier" (principal) + PEMS-BAY (secundario). METR-LA queda descartado.**
- *Bogotá Bitcarrier* (Secretaría de Movilidad, datos.movilidadbogota.gov.co; oct–nov 2022): tiempos de viaje observados por Bluetooth/WiFi, 15 min, 663 tramos con longitud, 8 semanas hábiles continuas; 10 rutas armadas (NQS, Av. Boyacá, Carrera 7.ª, Calle 80, Av. Caracas × 2 sentidos) con ~98.6 % de completitud. Cumple el criterio de F0. Es el análogo más realista (ciudad latinoamericana, corredores urbanos, huecos reales). Calle 26, Autopista Norte y Av. 68 no sirven (cadenas cortas o incompletas).
- *PEMS-BAY* (Zenodo 5146275, CC-BY-4.0; ene–jun 2017): velocidades de detectores en autopistas, 5 min → **se reagrega exactamente a 10 min y 96 franjas lun-vie 05:00-20:50**, igual que Guatemala, con 26 semanas hábiles y casi sin faltantes. 10 rutas de ~9.5 km (I-85, US-101, I-280, I-680, I-880 × 2 sentidos). Es el "gemelo estructural": permite probar SARIMA con periodo 96 y horizontes de 10/20 min que Bogotá (15 min) no tiene.
- *METR-LA*: sin autopista ni sentido en los metadatos, 8 % de faltantes; solo se usaría para probar huecos reales si hiciera falta.
- Consecuencia: el pipeline debe parametrizar el paso (`freq`) y la estacionalidad (`season_length`) en vez de fijar 10 min y 96. Resultados de ambos datasets solo en el Anexo B.

**D-12 (2026-11-04) — Parámetros de costo (`config/cost_params.yaml`).** Salario por hora = ingreso mensual total / 190.67 h (44 h/semana); bases: mínimo CE1 no agrícola 2026 + bonificación (Q22.30/h) y promedio ENEI urbano metropolitano 2025 (Q20.46/h). Fracciones del valor del tiempo 0.3 / 0.5 / 1.0 (Waters 1996; US DOT 2016). Combustible: consumo en ralentí 0.24 gal/h (rango 0.16–0.32, Argonne) × precio de referencia MEM (base regular Q30.69 el 2-nov; al corte se reemplaza por el promedio 4–27 nov). Pendiente verificar en fuente primaria: acuerdo de salario mínimo (Diario de Centro América) y ENEI (INE).

**D-13 (2026-11-05) — Esquema común del panel y parámetros de costo provisionales.**
- *Panel:* Guatemala, Bogotá y PEMS-BAY comparten el esquema de `src/traffic_gt/analysis/panel.py` (una fila por ruta × franja de día hábil, malla completa con NaN explícitos; `freq_min` = 10 o 15). `scripts/prepare_bogota.py` y `scripts/prepare_pems_bay.py` generan `data/external/*/panel.parquet` y reproducen exactamente la evaluación del 4-nov. Pseudo-retraso externo = Σ longitud/velocidad − Σ longitud/p95(velocidad) por tramo. Se excluyen festivos de Colombia y EE. UU.
- *Costo:* los valores de D-12 se usan tal cual como **provisionales** (decisión de Manuel). La verificación en fuente primaria se pospone a F4 (tarea 9); si no se logra, se declaran como fuente secundaria en el Anexo D.

**D-14 (2026-11-05) — Pipeline de modelos (F2): SARIMA estacional viable; perfiles HA "sin el propio día" como variable de LightGBM.**
- *SARIMA(1,0,1)(0,1,1)ₛ:* en PEMS-BAY (s = 96, 9–13 días de entrenamiento, como Guatemala) el ajuste tarda ≤ 48 s por ruta (media 24 s) y converge en las 10 rutas → **evidencia para mantener SARIMA estacional** (criterio: > 5 min o sin convergencia → Fourier). La decisión formal sigue fijada para el 16-nov, ya con datos de Guatemala. Los pronósticos multi-origen se calculan desde el estado filtrado con parámetros fijos (verificado contra `forecast` de statsmodels: idénticos).
- *LightGBM:* la variable "perfil HA de la franja objetivo" se calcula, en las filas de entrenamiento, excluyendo el propio día (leave-one-day-out). Sin esto, con 1–2 semanas el perfil contiene al objetivo y el modelo empeora fuera de muestra (skill a 15 min en Bogotá: 0.17 → 0.59).
- *Referencias:* además de HA (ruta × dow × hora, línea base oficial prometida), se reportan HA-franja, HA-pool, persistencia y naive estacional. En los datos de práctica la persistencia es fuerte a 10–15 min y el HA-pool supera al HA por dow con pocas semanas.

**D-15 (2026-11-06) — Panel de Guatemala (`dataset.py`): las banderas de QC no eliminan datos.**
- `qc_outlier` (duración > 3 × flujo libre o > p99.5 de la ruta) se usa **solo como señal de revisión**. El 5-nov marcó 57 franjas de Google que son congestión real (CES hasta 4.5 × flujo libre, +72 min a las 17:10); quitarlas borraría justo el fenómeno que se estudia. Los modelos y el costo usan todos los valores; las franjas marcadas se revisan contra la bitácora de eventos y se reportan en la tabla T2.
- Motivo de hueco adicional `antes_del_inicio` para las franjas previas a la primera consulta de cada proveedor (4-nov antes de 18:50; Mapbox antes de 20:30). No cuenta contra la completitud.
- `qc_route_drift` sí se usa para filtrar la comparación entre fuentes: Mapbox se desvía de la geometría fijada (CES 17–27 km frente a ~13 km; Petapa), 118 franjas el 5-nov. Google y TomTom no presentaron deriva.

**D-16 (2026-11-06) — Contexto (`context.py`): lluvia de Open-Meteo con la celda más cercana y ERA5 explícito.**
- Un punto por corredor (centroide de los puntos de apoyo de ambos sentidos), `cell_selection=nearest`: la opción por defecto elegía celdas con elevación parecida hasta ~7 km lejos del corredor. La grilla es de ~9 km, así que C3 y C4 comparten celda.
- Contraste con el archivo de Open-Meteo pidiendo `models=era5`: sin fijar el modelo, el archivo devuelve el mismo pronóstico para los días recientes (correlación 1, contraste inválido). ERA5 llega con ~6 días de rezago y una grilla de 0.25°.
- Para cada franja t se usa la lluvia de la última hora completa ≤ t (Open-Meteo reporta en H la lluvia de H−1 a H); no se guardan horas futuras.
- Calendario: días de pago 13-nov (el 15 cae domingo) y 30-nov; Black Friday 27-nov; sin feriados; vacaciones escolares = 1 todo el periodo.


**D-17 (2026-11-09) — Línea base oficial y contexto del puente de Villa Hermosa.**
- *Línea base oficial:* HA por ruta × día de la semana × hora (la prometida en el estudio). HA-pool, HA-franja, persistencia y naive estacional se reportan como referencias (D-14). Con pocos días de entrenamiento HA-pool puede superar a HA por dow; se documenta, no se cambia la línea base. Decisión de Manuel.
- *Puente de Villa Hermosa (C4, San Miguel Petapa):* según Manuel está habilitado, pero de forma polémica y bajo riesgo; se espera menor flujo por la zona. Se menciona como limitación/contexto en C4 (no se modela). Pendiente de fuente periodística si se cita en el informe.
- *Smoke backtest Guatemala (9-nov, entrenando 4-5 y probando 6-nov):* solo valida el pipeline; persistencia y LightGBM superan al HA (skill a 15 min ≈ 0.59 y 0.56), SARIMA no (−0.09). Sin conclusiones con 2 días.

**D-18 (2026-11-10) — Uso de los eventos atípicos en los modelos y columna `origen_hora`.**
- *Variable del modelo:* solo los eventos **conocibles antes del pronóstico** (`cierre_obra` y `evento_masivo` anunciados) entran a LightGBM como `evento_programado` (ruta × franja; sin hora = todo el día; `sentido` vacío o `ambos` = los dos sentidos). LightGBM se reporta **con y sin** esa variable. HA y SARIMA no la usan.
- *Imprevistos* (choques, ataques, averías, etc.) **no son variable del modelo**: se conocen después del hecho y algunas ventanas se dedujeron de los mismos datos de retraso (circularidad). Se usan solo en la evaluación: métricas con y sin franjas con evento, y cruce con los 20 errores más grandes (P16).
- *`origen_hora`* (nueva columna en `context/eventos_atipicos.csv`, después de `hora_fin`): `noticia` · `usuario` · `datos` (ventana deducida del retraso observado) · `sin_hora`. Las filas con `origen_hora = datos` no se usan en ningún análisis que compare el evento contra ese mismo retraso. Al 10-nov solo hay una (ataque en El Trébol, 5-nov, C3).
- Limitación: pocos casos (hasta el 9-nov, 259 franjas de Google con evento, 235 programadas, casi todas por las obras del AeroMetro en la CES), y la bitácora tiene sesgo de cobertura mediática (un evento no reportado no aparece). Decisión de Manuel; se fija antes del congelamiento del 24-nov.

**D-19 (2026-11-13) — Dataset único de modelado (feedback de la Actividad 04).**
- *Feedback:* en la Actividad 04 se entregaron 5 CSV (panel largo con 3 proveedores + bitácora, días revisados, calendario y lluvia); se pidió entregar **el único dataset que usa el modelo**.
- *Decisión:* `data/processed/dataset_modelo.parquet` (`traffic_gt.analysis.model_dataset`, corre al final de `sync_data.sh`). **Una fila = ruta × franja de 10 min de un día hábil** (llave `route_id × slot_local`; 10 rutas × 96 franjas por día). Base Google (objetivo D1 = `delay_s`); TomTom como columnas de flujo libre; Mapbox como columnas de concordancia; calendario, lluvia de la última hora ≤ t y banderas de eventos (D-18) ya cruzados. Diccionario: `docs/diccionario_dataset.md`.
- `run_backtest.py --dataset guatemala` lee este archivo; `scripts/export_dataset.py` lo exporta como **un solo CSV** (`data/export/dataset_modelo_guatemala_<ini>_a_<fin>.csv`) y borra los CSV sueltos anteriores.
- Los rezagos, promedios móviles y perfiles HA no van en el archivo: se calculan dentro de cada fold para no filtrar información del periodo de prueba.
- *Corrección colateral:* `rain_at_slots` ahora usa tolerancia de 1 h; antes, si la lluvia no llegaba hasta la fecha del panel, se arrastraba el último valor a los días siguientes.

**D-20 (2026-11-13) — Definición del retraso congelada (F1 tarea 5).**
- *Principal:* **D1 = `duration_s − static_duration_s` de Google** (s), por ruta × franja. Es el objetivo de todos los modelos y se usa **sin recortar** (16.1 % de franjas negativas con 6 días). Solo el costo usa `max(0, D̂)`.
- *Sensibilidad:* **D3 = duración de Google − flujo libre de TomTom** (`delay_tomtom_ff_s`), solo en las 8 rutas con distancia TomTom/Google < 5 % de diferencia. Se excluyen `c1_roosevelt_salida` (+16.5 %) y `c3_aguilar_batres_entrada` (+18.4 %): TomTom recorre otra ruta. `c3_aguilar_batres_salida` (+4.6 %) se incluye.
- *D2* (duración − p05 de entrenamiento) no es definición principal; se menciona como alternativa. Decisión de Manuel.

**D-21 (2026-11-13) — Periodos del día congelados (F1 tarea 5).**
- Regla: pico = medias horas en que la mediana del sentido dominante ≥ 75 % de su máximo (6 días, 5–12 nov).
- **Pico AM 06:00–10:59** (entrada +15 a +21 min, meseta larga) · **Valle 11:00–15:59** · **Pico PM 16:00–18:59** (salida +18 a +23 min; máximo del día 17:30) · **Resto** 05:00–05:59 y 19:00–20:50.
- Iguales para ambos sentidos; los resultados se reportan por sentido. Columna `periodo` en el dataset único (`pico_am`, `valle`, `pico_pm`, `resto`).
- Hallazgo a reportar: el pico AM de entrada dura ~5 h; posible efecto de vacaciones escolares y obras del AeroMetro (no separable; sin lenguaje causal). Decisión de Manuel.

**D-22 (2026-11-13) — Regresión sin rezagos como modelo de referencia (sugerencia del curso).**
- Se agregan `reg_lineal` (Ridge con ruta × hora y ruta × día de la semana) y `reg_lightgbm` (LightGBM con ruta, franja y día de la semana), ambos con `evento_programado` y `dia_pago` como exógenas (`models/regression.py`, `SeriesMatrix.exog`). Solo usan variables conocidas de antemano; el pronóstico no depende del horizonte.
- Entran a `DEFAULT_MODELS` de `run_backtest.py`, así que corren en los folds 1 y 2 como **referencias** (la línea base oficial sigue siendo HA, D-17). Objetivo para la presentación final: medir cuánto aporta el componente de serie de tiempo comparando LightGBM con y sin rezagos.
- Exploratorio previo (`scripts/exploratorio_regresion.py`, validación expandida 10–12 nov, formativo): skill vs HA a 15 min — LightGBM con rezagos 0.55, persistencia 0.52, `reg_lightgbm` 0.09, `reg_lineal` −0.12; a 60 min 0.18 / −0.13 / 0.09 / −0.10. Prueba de no fuga en `tests/test_splits_no_leakage.py`. Decisión de Manuel.

**D-23 (2026-11-16) — SARIMA estacional como modelo SARIMA oficial; el fallback con Fourier queda solo como respaldo.**
- *Evidencia con datos de Guatemala* (`scripts/decision_sarima.py`, validación expandida formativa: cada día del 10 al 13-nov se pronostica entrenando con todos los días hábiles anteriores; 10 rutas): SARIMA(1,0,1)(0,1,1)₉₆ frente a ARMA(1,1) + Fourier (K = 6) + dummies de dow.
  - Skill vs. HA a 15 min: 0.54 (IC 0.51–0.58) vs. 0.53 (0.47–0.57) → empate. A 60 min: **0.24 (0.19–0.29) vs. 0.13 (−0.04–0.21)**; MAE 3.83 vs. 4.38 min. Fourier aplana los picos y pierde a 30–60 min.
  - Ajuste: SARIMA 14–27 s por ruta en promedio (máximo 43 s con 7 días de entrenamiento), **10/10 rutas convergen los 4 días**. Fourier ~0.5 s, pero sin convergencia en 2 rutas (10-nov) y 4 rutas (11-nov).
  - Criterio de D-14 (> 5 min por ruta o sin convergencia → Fourier): SARIMA lo cumple con margen. Con 18 días al corte se espera ~1–2 min por ruta (por medir en el fold 1).
- *Decisión:* `sarima` (estacional) es el modelo SARIMA de los folds 1 y 2 y del informe (promesa P5, modelo visto en la maestría). `sarima_fourier` no entra a `DEFAULT_MODELS`; se menciona como respaldo evaluado. LightGBM y SARIMA quedan prácticamente empatados (a 15 min 0.55 vs. 0.54).
- Riesgo a vigilar: la diferencia estacional arrastra un día atípico al día hábil siguiente (p. ej. viernes → lunes); se revisa en el análisis de errores contra la bitácora (D-18). Tablas: `reports/tables/decision_sarima.csv` y `decision_sarima_ajuste.json`. Decisión de Manuel.

**D-24 (2026-11-24) — Configuración congelada con el fold 1 (tag `config-frozen`).**
- *Fold 1 (formativo):* entrenamiento 4–13 nov (8 días hábiles), prueba 16–20 nov; 10 rutas, 23,300 pronósticos por modelo y horizonte (`run_backtest.py --dataset guatemala --fold 1 --tag fold1` → `reports/tables/fold1_{resumen,route,period,evento}.csv`). Skill vs. HA a 15 / 60 min: SARIMA 0.58 (IC 0.56–0.60) / **0.29 (0.24–0.33)**; LightGBM 0.58 (0.56–0.60) / 0.20 (0.14–0.25); persistencia 0.53 / −0.12; `reg_lightgbm` 0.09 / 0.09; `ha_pool` 0.06 / 0.07. MAE a 15 min ≈ 2.0 min (HA 4.9).
- *HA oficial:* `ha` (ruta × día de la semana × hora), como se prometió (D-17). `ha_pool` es algo mejor en el fold 1 (skill 0.06–0.07) y queda como referencia, no como línea base.
- *SARIMA:* (1,0,1)(0,1,1)₉₆, elegido por **AIC total en el entrenamiento** entre 4 órdenes no estacionales con la parte estacional fija de D-23 (`scripts/seleccion_fold1.py` → `reports/tables/fold1_sarima_aic.csv`): 43,854.1 vs. (2,0,0) 43,854.9, (2,0,1) 43,861.5, (1,0,0) 43,905.7. 10/10 rutas convergen; ajuste 27.5 s por ruta en promedio (máx. 43 s), muy por debajo del umbral de D-14.
- *LightGBM:* objetivo = **retraso en nivel** (el residuo vs. HA pierde a 15–30 min: MAE medio 3.15–3.20 vs. 3.02–3.12). Hiperparámetros = los de `DEFAULT_PARAMS` (num_leaves 15, min_data_in_leaf 60, learning_rate 0.05, early stopping con el último día de entrenamiento). En la grilla de 12 combinaciones (`reports/tables/fold1_gbm_grid.csv`) la mejor (15 / 30) gana por 0.004 min de MAE medio, dentro del ruido; se conservan los valores previos para no ajustar a una sola semana.
- *Eventos (D-18):* se mantienen `gbm` y `gbm_sin_eventos`; en el fold 1 son equivalentes (solo un día de prueba con evento programado: inicio de la obra Camip del AeroMetro el 20-nov). Bitácora del 16–20 nov revisada el 24-nov con cobertura escasa del buscador.
- *Lluvia y Mapbox:* **no entran** a LightGBM. Lluvia: correlación con el retraso 0.05 y disponibilidad 57 %. Mapbox: otra medida del retraso (sin flujo libre propio) y una dependencia más; se usa solo para concordancia (F5).
- *Congelado:* `DEFAULT_MODELS` de `run_backtest.py`, horizontes 10/15/20/30/60 min (15 interpolado, D-07), periodos de D-21, métricas y bootstrap por día de `evaluate.py`. El fold 2 (23–27 nov) se corre después del corte del 27-nov sin cambiar nada de lo anterior. Los parámetros de costo siguen provisionales (D-13) y no forman parte de esta congelación. Decisión de Manuel.

**D-25 (2026-11-27) — Corte de datos y fold 2 con la configuración congelada; obra Camip registrada como evento programado del 23 al 27-nov.**
- *Corte:* `./scripts/sync_data.sh` a las 21:04 del 27-nov (después de la última franja, 20:50); 18 días hábiles (4–27 nov), 17,280 filas ruta × franja, D1 disponible 95.2 %, 96/96 franjas el 27-nov. Contexto (calendario y lluvia) reconstruido: lluvia disponible 100 %.
- *Evento programado:* la obra de la estación Camip del AeroMetro (anunciada el 20-nov, vigente hasta el 19-dic) se agregó a `context/eventos_atipicos.csv` como `cierre_obra` en C2 para el 23–27 nov **antes** de correr el fold 2, porque es información conocida de antemano (D-18). Esos días **no** se marcan como revisados en `dias_revisados.csv`: los imprevistos siguen pendientes de `/eventos-atipicos`.
- *Fold 2 (sumativo):* entrenamiento 4–20 nov, prueba 23–27 nov; código sin cambios desde `config-frozen`; 39 pruebas pasan. Skill vs. HA a 15 / 30 / 60 min: **SARIMA 0.62 / 0.46 / 0.31**, LightGBM 0.60 / 0.42 / 0.25, persistencia 0.57 / 0.33 / −0.02, `reg_lightgbm` 0.07 / 0.08 / 0.08. MAE a 15 min: SARIMA 2.00, LightGBM 2.14, HA 5.29 min. Sin el 27-nov (Black Friday) los valores casi no cambian (SARIMA 0.62 / 0.46 / 0.32). Tablas: `reports/tables/fold2_{resumen,route,period,black_friday}.csv` (sin `fold2_evento.csv`: ningún día de prueba tiene la bitácora revisada todavía).
- *Figuras del póster:* `scripts/figuras_poster.py` → `reports/figures/poster/P1–P9` (mapa de rutas con mapa base de OpenStreetMap, teselas en caché en `data/cache/`, no versionadas).

**D-26 (2026-11-28) — Horas perdidas y costo por tramo con el retraso observado; mapa del póster a 30 min.**
- *Método* (`scripts/costo_tramo.py`, usa `analysis/cost.py` v1): trabajador de referencia que sale a las 07:00 (entrada) y regresa a las 17:30 (salida) por el mismo corredor; retraso = `max(0, retraso de Google)` en esa franja, día por día (17 días con ambas franjas); se reporta la media entre días y el rango p25–p75, × 21 días hábiles. Escenario base: salario mínimo + bonificación, φ = 0.5, 0.24 gal/h × Q30.69 → Q18.52 por hora perdida (60 % tiempo, 40 % combustible).
- *Resultados (base):* Carretera a El Salvador 81 min/día, **28.3 h/mes, Q524/mes (12.3 % del salario mínimo)**; Aguilar Batres 17.6 h, Q326; Petapa 15.3 h, Q283; Roosevelt 12.9 h, Q238; CA-9 Norte 8.2 h, Q152. Matriz 2 × 3 (T8): Q111–Q839 al mes según corredor y escenario.
- *Pronóstico y costo:* con SARIMA a 30 min el costo del día (ida + vuelta) se estima con un error medio de **Q0.99** (HA: Q2.79), sobre un costo observado medio de Q13.21 por día (fold 2).
- El precio del galón sigue provisional (D-13); falta el promedio MEM 4–27 nov (F4 tarea 9). El mapa del póster usa el horizonte de 30 min (decisión de Manuel). Tablas: `reports/tables/costo_*.csv`; figuras P10–P12.

**D-27 (2026-12-11) — Póster final R5 y cierre del proyecto.**
- *Póster:* versión R5 (base R4-A) en la página "Ronda 5" del lienzo, para imprimir a 48 × 36 in. Texto mínimo ~23 pt impreso; figuras `P2_perfil_*_poster.png`, `P9m_mapa_solo_h30.png` y `P9e_error_por_ruta_h30.png` regeneradas con letra más grande y solo con datos hasta el 27-nov (D-25). Los escenarios de costo se muestran como rangos entre corredores (Q111–Q397, Q144–Q524, Q228–Q839) en lugar del mapa de calor P12.
- *Legibilidad:* un agente revisor estimó los tamaños impresos y la vista a 2 m; se aplicaron sus ajustes (mapa más grande, rutas pálidas con más color, etiquetas y nota del mapa más grandes, nombre "SARIMA estacional" uniforme).
- *Repositorio:* se hace público el 11-dic para que el QR del póster abra las referencias; antes se verificó que el historial no contiene llaves ni datos.
- *Cierre:* recolección terminada y recursos de nube desmontados el 11-dic (solo se conserva el bucket de datos crudos).
