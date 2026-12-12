# Estado del proyecto

> Punto de entrada de cada sesión. Lo actualiza `/cerrar-sesion` al terminar.
> El plan completo está en [`plan_siguientes_pasos.md`](plan_siguientes_pasos.md) y las decisiones en [`decisiones.md`](decisiones.md).

**Fase actual:** Proyecto finalizado (11-dic-2026). Póster final R5 listo para imprimir (D-27); recolección terminada y nube desmontada.
**Próximo paso concreto:** ninguno. Si se retoma: imprimir el póster R5 a 48 × 36 in desde el lienzo.
**Fecha de entrega:** primeras dos semanas de diciembre 2026 (fecha exacta pendiente). Plan mínimo si es el 7-dic: ver [F6](fases/F6_redaccion_y_entrega.md).

## Avance por fase

| Fase | Archivo | Fechas | Estado |
|---|---|---|---|
| — | [Operación diaria del recolector](fases/00_operacion_diaria.md) | 4-nov → 11-dic | 🟢 Terminada (pausada y desmontada el 11-dic) |
| F0 | [Arranque](fases/F0_arranque.md) | 5–8 nov | 🟢 Completa (5-nov) |
| F1 | [Datos y análisis exploratorio](fases/F1_datos_y_eda.md) | 9–13 nov | 🟢 Completa (13-nov) |
| F2 | [Pipeline de modelos con Bogotá](fases/F2_pipeline_modelos_bogota.md) | 9–18 nov | 🟢 Completa (D-23 el 16-nov) |
| F3 | [Fold 1: evaluación formativa](fases/F3_fold1_formativo.md) | 21–24 nov | 🟢 Completa (D-24, `config-frozen` el 24-nov) |
| F4 | [Corte y evaluación sumativa](fases/F4_corte_y_evaluacion_sumativa.md) | 27–29 nov | 🟡 En curso (corte y fold 2 el 27-nov) |
| F5 | [Costo, escenarios, fuentes y demostración](fases/F5_costo_escenarios_demo.md) | 30 nov – 2 dic | ⚪ Pendiente |
| F6 | [Redacción y entrega](fases/F6_redaccion_y_entrega.md) | 30 nov – 4 dic (buffer 11-dic) | ⚪ Pendiente |

Leyenda: ⚪ pendiente · 🟡 en curso · 🟢 completa / estable · 🔴 bloqueada

## Fechas que no se mueven

| Fecha | Hito |
|---|---|
| ~~dom 8-nov~~ | ~~Decisión sobre Bogotá~~ ✅ tomada el 4-nov (D-11) |
| ~~vie 13-nov~~ | ~~Congelar definición del retraso y periodos pico/valle~~ ✅ D-20 y D-21 |
| ~~lun 16-nov~~ | ~~Decisión SARIMA estacional vs. fallback Fourier~~ ✅ D-23 |
| mié 18-nov 18:00 | Entrega de la Actividad 5 (avance preliminar) |
| ~~mar 24-nov~~ | ~~Congelar configuración de modelos~~ ✅ tag `config-frozen` (D-24) |
| ~~vie 27-nov 20:50~~ | ~~Corte de datos para el análisis~~ ✅ 21:04 (D-25) |
| mié 2-dic | Borrador completo del informe |
| vie 4-dic 21:00 | Versión candidata; pausar Cloud Scheduler |

## Bitácora de sesiones

<!-- La más reciente arriba. Formato: fecha · qué se hizo · qué sigue · bloqueos -->

### 2026-12-11
- **Hecho:** rondas 3, 4 y 5 del póster en el lienzo (https://claude.ai/artifact/T84UYYKTjc9cBfhrFsT3kJ). R3: correos, introducción, objetivos, metodología en 4 pasos, conclusiones y QR a `reports/informe/referencias.md`. R4: lateral de R3-B + banda de conclusiones de R3-C; Manuel elige **R4-A** y se separa el mapa del error por ruta (P9m y P9e). **R5 (final):** letra más grande en todo el póster y en las figuras, metodología en palabras clave, escenarios de costo como lista, columna 3 más ancha, panel azul pálido y limitaciones en durazno; revisión de legibilidad a 2 m con un agente y sus ajustes aplicados (mapa más grande y con más contraste). `figuras_poster.py` filtra al corte del 27-nov. Recolección pausada y recursos de nube desmontados (ver `bitacora_recoleccion.md`). Repositorio hecho público para que funcione el QR. **D-27.**
- **Sigue:** nada; proyecto finalizado.
- **Bloqueos:** ninguno. Logo oficial en alta resolución tomado de la página "Nuestro logo" de galileo.edu (texto pasado a blanco para el encabezado oscuro).

### 2026-11-29
- **Hecho:** ronda 2 del póster sobre la versión A (página "Ronda 2" del mismo lienzo): R2-A tres columnas, R2-B mapa protagonista, R2-C dos bandas de color. Cambios pedidos: header azul oscuro con logo de Universidad Galileo (versión web, 266 px), Instituto de Investigación de Operaciones, Maestría en Data Science y los 3 integrantes; números de sección en color; diagrama de recolección (componente `Recoleccion`, se reutiliza en las 3); horas y Q de los 5 corredores en tabla (sin destacar uno); perfiles y costo por hora de salida separados por corredor (`P2_perfil_*.png`, `P11_costo_*.png`); gráfica de error por horizonte en lugar de la de barras 15/30/60; sección de limitaciones. Guion actualizado en una nota del lienzo.
- **Decisión (29-nov):** Manuel elige **R2-A** como base; el error por horizonte pasa a la versión ancha (`P5_error_por_horizonte_ancho.png`), del mismo ancho que el mapa.
- **Sigue:** afinar R2-A; conseguir el logo en alta resolución; QR; `/eventos-atipicos` 23–27 nov; F4 tareas 3, 5, 7 y 9.
- **Bloqueos:** ninguno.

### 2026-11-28
- **Hecho:** **segunda parte de la pregunta** (horas y costo por persona que recorre el tramo): `scripts/costo_tramo.py` → `reports/tables/costo_*.csv` y figuras P10 (horas y Q al mes por corredor), P11 (costo por viaje según la hora de salida), P12 (6 escenarios). **D-26.** Mapa del póster a 30 min. **Borrador del póster en Claude Design** (48 × 36 in, 4 versiones: A mapa al centro, B dos preguntas, C números grandes en oscuro, D recorrido 1-2-3; guion de ~2 min como nota en el lienzo): https://claude.ai/artifact/T84UYYKTjc9cBfhrFsT3kJ
- **Hallazgos:** CES 28.3 h/mes ≈ Q524 (12.3 % del salario mínimo); CA-9 Norte 8.2 h ≈ Q152. 60 % del costo es tiempo y 40 % combustible. El error del pronóstico SARIMA vale ~Q1 por día.
- **Sigue:** elegir versión/elementos del póster; `/eventos-atipicos` 23–27 nov; F4 tareas 3, 5, 7 y 9 (precio MEM promedio → rehacer costo).
- **Bloqueos:** ninguno. Pendiente de Manuel: nombre de la universidad/logo y QR para el póster.

### 2026-11-27
- **Hecho:** **corte de datos** (`sync_data.sh` a las 21:04; 18 días hábiles, 17,280 filas; 96/96 franjas el 27-nov) y contexto reconstruido. Obra Camip del AeroMetro registrada como evento programado en C2 del 23 al 27-nov (días sin marcar como revisados). **Fold 2 sumativo** con el código de `config-frozen` (39 pruebas OK): skill vs. HA a 15/30/60 min SARIMA 0.62/0.46/0.31, LightGBM 0.60/0.42/0.25, persistencia 0.57/0.33/−0.02; MAE a 15 min SARIMA 2.0 min vs. HA 5.3. Con y sin el 27-nov casi igual (`fold2_black_friday.csv`). **D-25.** `scripts/figuras_poster.py` → `reports/figures/poster/`: P1 heatmap, P2 perfiles por corredor, P3 histograma, P4 concordancia, P5 error por horizonte, P6 mejora vs. HA, P7 error por periodo, P8 un día de prueba (CES salida, 25-nov), P9 mapa de las 10 rutas coloreado por la mejora de SARIMA vs. HA con panel de MAE por ruta (15, 30 y 60 min).
- **Hallazgos:** SARIMA mejora a HA en las 10 rutas a 30 min (37 % Roosevelt entrada a 59 % CES entrada); la mayor ventaja está en CES entrada, donde HA falla por mucho (MAE 11.8 min). En el pico PM SARIMA (3.3) supera claramente a LightGBM (3.9) a 30 min.
- **Sigue:** ver "Próximo paso concreto".
- **Bloqueos:** ninguno. Pendiente de Manuel: elegir las figuras del póster y el horizonte del mapa (15 o 30 min).

### 2026-11-24
- **Hecho:** **F3 completa.** Fold 1 de Guatemala (train 4–13, test 16–20 nov; `reports/tables/fold1_*.csv`). `scripts/seleccion_fold1.py`: SARIMA (1,0,1)(0,1,1)₉₆ por AIC (4 órdenes) y grilla de 12 combinaciones de LightGBM. **D-24**: HA oficial = `ha`, SARIMA (1,0,1), LightGBM en nivel con parámetros por defecto, lluvia y Mapbox fuera de LightGBM; commit `e6b94e1` + tag **`config-frozen`** subidos a GitHub. `src/traffic_gt/analysis/cost.py` v1 (viaje/día/mes, tiempo + combustible, % del salario, matriz 2 × 3, trabajador de referencia) + `tests/test_cost_formula.py` (7 casos a mano; 39 pruebas). Eventos atípicos 16-nov (repetido) a 20-nov: estación 3 Camip del AeroMetro (bulevar Liberación, 20-nov al 19-dic); la etapa de la Estación 2 terminó antes, sin filas del 17-nov en adelante. Metodología del informe al ~70 % (secciones 4.6–4.13).
- **Hallazgos (fold 1):** skill vs. HA a 15 / 60 min: SARIMA 0.58 / 0.29, LightGBM 0.58 / 0.20, persistencia 0.53 / −0.12, `reg_lightgbm` 0.09 / 0.09; MAE a 15 min ≈ 2.0 min (HA 4.9). SARIMA gana a 30–60 min, sobre todo en los picos. `gbm` ≈ `gbm_sin_eventos`. Recolector 96/96 franjas del 17 al 23-nov.
- **Sigue:** ver "Próximo paso concreto". El buscador indexa poco las notas recientes: probar páginas índice de Prensa Libre y Emisoras Unidas directamente.
- **Bloqueos:** ninguno. Pendiente de Manuel: confirmar si se entregó la Actividad 5 (18-nov); borrar `Transcripcion-clase.txt` y decidir qué hacer con el PDF de la Actividad 5 (sin versionar).

### 2026-11-16
- **Hecho:** **D-23: SARIMA estacional oficial**, Fourier queda como fallback fuera de `DEFAULT_MODELS` (`scripts/decision_sarima.py`, validación expandida 10–13 nov → `reports/tables/decision_sarima*.{csv,json}`; skill vs HA 0.54 vs 0.53 a 15 min y 0.24 vs 0.13 a 60 min). **F3 tarea 2b:** `evento_programado` en LightGBM (`evento_prog_t`), modelo `gbm_sin_eventos`, columnas `con_evento`/`bitacora_revisada` y `metrics_evento.csv` (solo días revisados); 3 pruebas nuevas. Eventos atípicos del 13-nov (5) y 16-nov (3, preliminar). Documento del avance para la Actividad 5 (artifact de Claude) validado contra la transcripción de la clase y contra el PDF del equipo; `scripts/figuras_actividad5.py` → `reports/figures/A5_*.png` (histograma del retraso, heatmap de concordancia, error por horizonte y mejora vs HA) y `reports/tables/A5_concordancia_spearman.csv`.
- **Hallazgos:** concordancia Google–Mapbox **0.81** (Spearman dentro de ruta, mediana de 10; CES entrada 0.45). La cifra anterior de 0.16 comparaba contra el retraso de Mapbox respecto a su típico (otra medida; 0.33 dentro de ruta). Lluvia vs retraso 0.05. Smoke 13-nov: gbm 0.575 vs gbm_sin_eventos 0.570 a 15 min.
- **Sigue:** ver "Próximo paso concreto". Decidir antes del 24-nov si lluvia/Mapbox entran a LightGBM.
- **Bloqueos:** ninguno. Pendiente de Manuel: link de Drive en la Actividad 5; borrar `Transcripcion-clase.txt` (no versionado).

### 2026-11-13
- **Hecho:** feedback de la Actividad 04 → **dataset único de modelado** (D-19): `model_dataset.py` → `data/processed/dataset_modelo.parquet`, una fila por ruta × franja (Google + TomTom + Mapbox + calendario + lluvia + eventos + `periodo`), lo usan `run_backtest.py` y `export_dataset.py` (un solo CSV) + `docs/diccionario_dataset.md`. Corregido `rain_at_slots` (tolerancia 1 h). Eventos atípicos del 9 al 12-nov (10 filas: ataques armados en CA-9 9 y 11-nov, accidente en km 17 Interamericana que afectó Roosevelt salida 11-nov, lluvia intensa en C3/C4 12-nov, AeroMetro diario). Notebooks 01 y 02 regenerados (7 días). **F1 completa:** D-20 (D1 principal sin recortar; D3 en 8 rutas) y D-21 (pico AM 06:00–10:59, valle 11:00–15:59, pico PM 16:00–18:59, resto). 29 pruebas.
- **Exploratorio (sugerencia del curso):** `scripts/exploratorio_regresion.py` compara regresión sin rezagos (Ridge y LightGBM con ruta, franja, dow, evento programado, día de pago) contra HA, persistencia y LightGBM con rezagos; validación expandida 10–12 nov. Skill vs HA a 15 min: LightGBM con rezagos 0.55, persistencia 0.52, regresión LightGBM 0.09, Ridge −0.12; a 60 min 0.18 / −0.13 / 0.09 / −0.10. La regresión sin rezagos ≈ un HA suavizado; entra como modelo de referencia en los folds (D-22, `models/regression.py`) para medir en la presentación final cuánto aportan los rezagos. `evaluate.PERIODS` alineado con D-21 (+ prueba).
- **Hallazgos:** pico AM de entrada largo (~5 h, mediana 18.4 min); pico PM de salida mediana 21 min. Sin explicación en noticias para el exceso de CES y CA-9 entrada la mañana del 10-nov.
- **Sigue:** ver "Próximo paso concreto".
- **Bloqueos:** ninguno.

### 2026-11-10
- **Hecho:** respuestas para la Actividad 04 del curso (clase 05: ¿los datos permiten responder la pregunta?): veredicto = reformular la pregunta (zona → tramo corredor × sentido; trabajador → persona que recorre el tramo), redefinir D1 (target = estimación de Google, `max(0, ·)`) y sumar la bitácora de eventos; tabla constructo/dimensión/proxy, población objetivo vs. muestra, sesgos y conclusiones defendibles. `sync_data.sh` (panel hasta el 9-nov). `scripts/export_dataset.py` → `data/export/` (no versionada): panel CSV con `evento_atipico`, `evento_programado`, `evento_tipo` y calendario + eventos, días revisados, calendario y lluvia en CSV. D-18: eventos programados como variable de LightGBM (con y sin), imprevistos solo en evaluación; nueva columna `origen_hora` en la bitácora (1 evento con hora deducida de los datos: El Trébol 5-nov) y skill `/eventos-atipicos` actualizada.
- **Hallazgos (4 días):** 16.4 % de franjas de Google con retraso negativo; `static_duration_s` constante por ruta (CV 0 %); 8.6 % de franjas de Google con evento (235 de 259 programadas, casi todas obras del AeroMetro en la CES). 10-nov: 9 consultas de TomTom con 503 a las 08:30 (Google sin fallas).
- **Sigue:** ver "Próximo paso concreto". Implementar `evento_programado` (F3 tarea 2b) antes del fold 1. No se hicieron los eventos del 9/10-nov ni la regeneración de notebooks previstos para hoy.
- **Bloqueos:** ninguno. Pendiente de Manuel: subir `data/export/` a Drive (acceso restringido por términos de Google Maps Platform).

### 2026-11-09
- **Hecho:** eventos atípicos del 6-nov (2 filas: choque en el viaducto de la 12 calle/C3 de ~medio día y obras del AeroMetro en bulevar Liberación/C2); 9-nov queda `preliminar, repetir`. `sync_data.sh` (panel hasta el 6-nov), `build_context.py` y smoke backtest de Guatemala con HA, SARIMA y LightGBM (solo valida el pipeline; D-17). F1 tarea 4: `notebooks/02_eda_retraso.ipynb` con F2, F3, T4 y T5; notebook 01 re-ejecutado. Decisión D-17: línea base oficial = HA ruta × dow × hora; puente de Villa Hermosa habilitado pero riesgoso (contexto C4).
- **Hallazgos (3 días):** entrada con retraso alto desde la mañana (CES mediana 27.6 min, Aguilar Batres 20.3); salida crece desde las 12:00 con pico 16:00-18:30 (CES salida > 50 min); hasta 29 % de franjas con retraso negativo (CA-9 Norte salida) → `max(0, D̂)` en costo.
- **Sigue:** ver "Próximo paso concreto"; congelar D1 y periodos el 13-nov; decisión SARIMA el 16-nov.
- **Bloqueos:** ninguno.

### 2026-11-06
- **Hecho:** eventos atípicos del 4 y 5-nov (5 filas: ataque armado en El Trébol/C3, bus averiado en ruta al Atlántico/C5, trabajos en bulevar Liberación/C2 ×2, concierto en Explanada 5/C2 con confianza baja). F1 tareas 1–3: `dataset.py` (panel v1 con 3 proveedores, motivos de hueco y banderas; corre al final de `sync_data.sh`), `context.py` + `build_context.py` (calendario y lluvia), notebook 01 de calidad (F4, T2, T3). `run_backtest.py --smoke` funciona con Guatemala. Decisiones: D-06 corregido (Mapbox desde 20:30), D-15 (banderas no eliminan datos), D-16 (lluvia). 24 pruebas.
- **Hallazgos:** completitud 100 %; `qc_outlier` marca congestión real en la CES (TTI hasta 4.5); Mapbox se desvía en CES y Petapa; TomTom recorre otra ruta en Roosevelt salida (+16.5 %) y Aguilar Batres entrada (+18.4 %), y su flujo libre es menor que el de Google (razón 1.03–1.56).
- **Sigue:** eventos del 6 y 9-nov; smoke backtest con todos los modelos; notebook 02 (EDA). Para el 13-nov: congelar D1 como principal y proponer D3 solo en rutas con distancia Google/TomTom parecida (< ~5 %). Pendientes: verificar si sigue cerrado el puente de Villa Hermosa (C4); confirmar línea base oficial HA antes de F3.
- **Bloqueos:** ninguno.

### 2026-11-05 (2.ª sesión)
- **Hecho:** F2 casi completa. `splits.py` (folds semanales y de Guatemala, horizonte de 15 min interpolado), `baseline.py` (HA, HA-franja, HA-pool, persistencia, naive estacional), `sarima.py` (SARIMA estacional + respaldo Fourier, pronóstico multi-origen exacto), `gbm.py` + `features.py` (LightGBM directo por horizonte, perfiles HA sin el propio día), `evaluate.py` (MAE/RMSE, skill, IC bootstrap por día), `scripts/run_backtest.py`, notebook 03 (curva de aprendizaje) y 16 pruebas. Bogotá y PEMS-BAY: SARIMA es el mejor; skill vs. HA a 15 min ≈ 0.55–0.65 (D-14).
- **Sigue:** eventos atípicos del 4 y 5-nov; F1 (`dataset.py`, contexto, EDA). Pendiente de decisión de Manuel (antes de F3): confirmar HA ruta × dow × hora como línea base oficial (HA-pool como referencia).
- **Bloqueos:** ninguno.

### 2026-11-05
- **Hecho:** F0 completa. Parámetros de costo con fuentes (D-12), usados como provisionales (D-13; verificación en F4). Esqueleto del informe en `reports/informe/` (caps. 1–4 con texto de A2/A3, referencias APA). Esquema común del panel (`analysis/panel.py`) y paneles de práctica de Bogotá (25,600 filas) y PEMS-BAY (120,960 filas). 6 pruebas pasando.
- **Sigue:** F1 `dataset.py` y F2 `splits.py`; eventos atípicos del 4 y 5-nov.
- **Bloqueos:** ninguno.

### 2026-11-04 (2.ª sesión)
- **Hecho:** evaluados los datasets de práctica con 2 agentes → Bogotá Bitcarrier cumple (10 rutas, 98.6 %) y PEMS-BAY como gemelo estructural de 10 min (D-11); skill `/eventos-atipicos` creada y probada (sin eventos el 4-nov; noticias del mismo día aún no indexadas); bitácoras `context/` y `docs/bitacora_recoleccion.md` creadas.
- **Sigue:** parámetros de costo (F0-4), esqueleto del informe (F0-5), scripts `prepare_*`; revisar eventos del 4 y 5-nov el viernes por la mañana.
- **Bloqueos:** ninguno.

### 2026-11-04
- **Hecho:** recolector desplegado (Cloud Run Job + Scheduler, cada 10 min, lun-vie 05:00-20:50) con Google, TomTom y Mapbox; 5 corredores × 2 sentidos fijados; cuota diaria de Routes API (1,100); alerta por correo; repositorio privado en GitHub. Probados Mapbox (incorporado) y HERE (descartado). Plan maestro generado y dividido en fases.
- **Sigue:** F0 — evaluar datos de Bogotá, crear bitácora de eventos atípicos, investigar parámetros de costo.
- **Bloqueos:** ninguno.
