# Plan de trabajo: predicción del retraso por congestión y método de costo (Ciudad de Guatemala)

> **Actualización 2026-11-04 (después de generar este plan):** se probaron Mapbox y HERE.
> - **HERE: descartado.** Sin tráfico en Guatemala (duración = base = típica en las 10 rutas; Traffic Flow e Incidents v7 vacíos).
> - **Mapbox: incorporado al recolector desde el 2026-11-04 20:50** (escenario A de la sección 7). Aporta `duration_s` (actual),
>   `typical_duration_s` (típico para esa hora), `congestion_known_share`, `congestion_mean` y `congestion_high_share` (congestión por segmento 0-100).
>   **No** expone flujo libre, así que su "retraso" se define como `duration_s - typical_duration_s` (desviación respecto a lo típico) o contra el
>   flujo libre de Google/TomTom (variante D3). En la prueba simultánea, Mapbox mostró menos congestión que Google (p. ej. CES salida +3.6 vs +21.1 min).
> - Las variables de Mapbox (tiempo típico y congestión por segmento) pueden entrar como **features** del LightGBM y como evidencia de concordancia (sección 7).


> **Decisiones del 2026-11-04 (posteriores al plan):** la recolección se mantiene cada 10 min (sin cambios); horizonte de 15 min por
> interpolación (D-07); costo **por tramo de corredor** (D-08); **un solo integrante** hace todo, por lo que la sección 10 (reparto) queda sin efecto (D-09).
> Para el trabajo diario usar `docs/ESTADO.md` y los archivos de `docs/fases/`; este documento es la referencia detallada.

## 0. Lo que encontré en el repositorio y por qué cambia el plan

- **Recolector (`src/traffic_gt/collector.py`, `providers.py`).** Guarda `duration_s`, `static_duration_s` y `distance_m` de Google. De TomTom guarda además `historic_duration_s` y `traffic_delay_s`. No hay código de análisis todavía. `.gitignore` excluye `data/`, así que las bitácoras manuales deben vivir en una carpeta versionada (propongo `context/`).
- **`scripts/build_dataset.py`.** Ya calcula `delay_s = duration_s - static_duration_s` y elimina duplicados por (slot, proveedor, ruta). No construye la malla de 96 franjas, así que los huecos quedan implícitos.
- **El primer día está incompleto.** El 4-nov solo tiene 13 franjas (18:50–20:50). El primer día completo es el jueves 5-nov.
- **Costo de Google.** Son 96 × 10 = 960 solicitudes al día. Del 4 al 30-nov son unas 18,000 solicitudes. Menos 5,000 gratis, quedan unas 13,000 × USD 10/1000, aproximadamente **USD 130 en noviembre**. Diciembre (1–4) cabe en la cuota gratuita. Conviene confirmarlo en Billing la primera semana.
- **Calendario.** Del 5-nov al 4-dic **no hay feriados nacionales** (el 1-nov cae domingo). El ciclo escolar MINEDUC ya terminó, así que todo el periodo es vacaciones escolares. Las dos variables serán constantes: se documentan, no se modelan. En cambio sí hay eventos con variación:
  - Quincenas: viernes 13-nov (el 15 es domingo) y lunes 30-nov.
  - **Black Friday: viernes 27-nov, que es justo el día de corte.**
  - Inicio de la temporada de aguinaldo y compras (primera quincena de diciembre).
- **Lluvia.** Noviembre y diciembre son época seca en Guatemala. Es probable que la lluvia sea casi siempre 0; eso se reporta como hallazgo y no como falla.

---

## 1. Matriz de trazabilidad (promesa → entregable → fecha → criterio de "hecho")

A2 = Actividad 2, A3 = Actividad 3. Las fases F0–F6 se definen en la sección 2.

| # | Promesa (fuente) | Entregable concreto | Fase / fecha | Criterio de "hecho" |
|---|---|---|---|---|
| P1 | Serie temporal de tiempos de viaje y retraso en días laborales, por corredor y franja, con Google (A3, OE1) | `data/processed/panel.parquet`: malla completa ruta × día × 96 franjas, con NaN explícitos y banderas de calidad. Tabla T2 de calidad | F1, 13-nov (v1); F4, 28-nov (final) | Completitud ≥ 98 % de celdas en el corte. Cero duplicados. Cada NaN explicado en la bitácora |
| P2 | "Complementada con otras fuentes abiertas cuando estén disponibles" (A3, OE1) | TomTom como flujo libre independiente. Mapbox o HERE si muestran tráfico vivo. Sección "Fuentes de datos" que justifica cada inclusión o exclusión | Decisión el 9-nov; análisis en F5 | Decisión registrada en `docs/decisiones.md` con evidencia (n.º de franjas con retraso distinto de 0) |
| P3 | Evidencia sobre la "exactitud de los datos de Google en Guatemala" (A2 gap, A3 OG "medir") | Notebook `07_fuentes_comparacion.ipynb`. Tabla T9 de concordancia entre fuentes y plausibilidad frente a Ramírez Guzmán (2019). Limitación explícita: sin verdad de campo | F5, 2-dic | Se reporta concordancia (no exactitud) con métricas cuantitativas y la limitación redactada |
| P4 | Modelo base: promedio histórico por hora y día de la semana (A3, DSR) | `models/baseline.py` (variantes HA-dow-hora, HA-dow-franja y HA-franja) | F2, 13-nov | Corre en Bogotá y en Guatemala. Calculado solo con datos de entrenamiento (prueba de no fuga) |
| P5 | SARIMA (A3, diseño) | `models/sarima.py`, un modelo por ruta | F2, 18-nov | 10 rutas ajustadas en cada fold, con diagnóstico Ljung-Box en anexo. Si no converge, fallback documentado |
| P6 | Gradient boosting (A3, diseño) | `models/gbm.py`: LightGBM global, directo por horizonte | F2, 18-nov | Pronósticos para todos los horizontes y folds. Importancia de variables reportada |
| P7 | Validación cronológica: entrenar con semanas anteriores y probar con posteriores, sin particiones aleatorias (A3, temporalidad) | `splits.py` con folds semanales expanding window y una prueba unitaria de no solapamiento | F2, 13-nov | Test que garantiza `max(train) < min(test)` y que las features solo usan información ≤ t |
| P8 | RMSE y MAE por horizonte de 15/30/60 min (A3) | Tabla T5 (modelo × horizonte) y figura F6 (curva de degradación) | F4, 29-nov | Las tres métricas prometidas presentes, con la nota metodológica sobre los 15 min (sección 4.4) |
| P9 | Comparación por zona y horario (A3, enfoque) | Tablas T6 (corredor × sentido) y T7 (pico mañana, valle, pico tarde). Figura F7 | F4, 29-nov | Las 10 rutas × 3 periodos × 3 modelos × 4 horizontes |
| P10 | Alcance descriptivo: cuánto y con qué frecuencia, por corredor, día y franja (A3) | `02_eda_retraso.ipynb`. Figuras F2 (heatmap) y F3 (perfiles con banda p10–p90). Tabla de % de franjas con retraso ≥ 5/10 min | F1, 17-nov (v1); F4 (final) | Figuras regeneradas desde el corte del 27-nov |
| P11 | Alcance correlacional: hora, día, corredor y calendario frente a retraso, en lenguaje de asociación (A3) | Sección de asociación: medianas por día de la semana y franja, quincena, Black Friday. Correlación de Spearman con lluvia si hay variación | F4 | Texto revisado: cero usos de "causa" o "efecto de" |
| P12 | Método que traduce el retraso predicho en horas perdidas y costo por trabajador, por viaje, día y mes (A3, OE3) | `cost.py`, `config/cost_params.yaml` con fuentes y tabla T8 | F3, 20-nov (v1); F5 (final) | Fórmula escrita en el informe. Prueba unitaria con un caso calculado a mano |
| P13 | Sensibilidad ante distintos valores del tiempo (A3, OE3, FEDS) | Figura F9 (tornado) y tabla de escenarios (fracción × salario base) | F5, 1-dic | Al menos 6 escenarios de valor del tiempo y un tornado con 6 o más parámetros |
| P14 | Escenarios de hora de salida (p. ej. salir 30 min antes), reportados como hipotéticos (A3, diseño) | Figura F11 (costo vs. hora de salida) y tabla de Δ costo para ±30 min | F5, 2-dic | Redactado como "costo estimado del escenario", no como efecto |
| P15 | Supuesto de una persona por vehículo (A3, DSR) | Parámetro `ocupacion=1` en `cost_params.yaml` y un párrafo de limitación | F3 | Aparece en la fórmula, en la tabla de supuestos y en las limitaciones |
| P16 | Registro de día, hora, feriados, calendario escolar, lluvia y eventos atípicos, usados en modelos o para interpretar errores grandes (A3, diseño) | `context/calendario.csv`, `context/lluvia_horaria.parquet`, `context/eventos_atipicos.csv`. Tabla T3 | Continuo desde el 5-nov; cerrado el 28-nov | Bitácora con revisión diaria. Los 20 errores más grandes de cada modelo se cruzan con la bitácora (tabla en anexo) |
| P17 | Sin hipótesis estadísticas; descriptivo-predictivo (A3) | Diebold-Mariano o bootstrap solo como complemento descriptivo de incertidumbre | F4 | Texto que lo enmarca como "cuantificación de incertidumbre de la diferencia", sin H₀/H₁ |
| P18 | Limitación del periodo nov–dic y pocos datos (A3, temporalidad) | Sección de limitaciones con cuantificación (n.º de días y n.º de obs. por celda de HA) | F6 | Párrafo con números concretos |
| P19 | DSR con las 6 actividades de Peffers: demostración en uno o más corredores con un trabajador típico y su hora de salida; comunicación con informe y presentación (A3) | `08_demostracion.ipynb` y CLI `traffic-gt-costo`. Informe estructurado por Peffers. Presentación | F5–F6 | La demo corre de punta a punta en < 1 min desde el repositorio limpio |
| P20 | FEDS: evaluación artificial, ciclos formativos y evaluación sumativa (A3) | Fold 1 = formativo (se usa para elegir configuraciones). Fold 2 = sumativo. Semana 5 = holdout opcional | F3–F5 | La configuración se congela antes de mirar el fold 2 (commit con tag `config-frozen`) |
| P21 | Conocimiento producido: (a) qué tan predecible es el retraso, (b) degradación por horizonte, (c) qué domina el costo, tiempo o combustible (A3) | Tres párrafos "respuesta" en la discusión, cada uno con su indicador (sección 8.4) | F6, 3-dic | Cada uno con un número y su intervalo |
| P22 | Exaptación (Gregor & Hevner, 2013) (A3) | Párrafo en la discusión | F6 | Presente |
| P23 | El recolector no forma parte del artefacto; es el instrumento (A3) | Sección "Instrumento de recolección" en métodos y anexo de reproducibilidad | F6 | Separado de "Artefacto" en el informe |
| P24 | Separar tiempo esperado (flujo libre) del retraso, como en Wang et al. (A2) | Definición D1 del retraso y variantes D2 y D3 (sección 3.1) | F1, 13-nov | Definición congelada el 13-nov |
| P25 | Indicadores de Calatayud: horas perdidas y costo monetario del tiempo; gasto en transporte → combustible (A2) | Columnas `horas_perdidas`, `costo_tiempo_q`, `costo_combustible_q` en T8 | F5 | Presentes |
| P26 | Fuera de alcance: causas, evaluación de políticas, fines de semana, otras ciudades, productividad (A3) | Bogotá solo en anexo técnico (sección 5) | Todo el proyecto | Ningún resultado de Bogotá en el cuerpo del informe |

---

## 2. Fases y calendario (5-nov → entrega 7–11 dic)

Cortes de datos por semana:

| Semana | Días | Contenido |
|---|---|---|
| S1 | 4-nov (parcial), 5–6 nov | 2.1 días |
| S2 | 9–13 nov | 5 días |
| S3 | 16–20 nov | 5 días |
| S4 | 23–27 nov | 5 días; corte de análisis |
| S5 | 30-nov a 4-dic | Holdout opcional |

**F0. Arranque, en paralelo a la recolección (jue 5 – dom 8 nov)**
- Verificación diaria con `scripts/status.py`, ampliado a un QC mínimo (sección 3.2). Crear `docs/bitacora_recoleccion.md`.
- Crear `context/eventos_atipicos.csv` y asignar un responsable rotativo diario (10 min al final del día).
- Probar Mapbox y HERE en las 10 rutas durante 2 días (5–6 nov) en franjas pico. **Decisión el lunes 9-nov** (sección 7).
- Descargar y evaluar Bogotá. **Decisión el domingo 8-nov**; si no sirve, METR-LA a más tardar el martes 10.
- Investigar parámetros económicos con fuentes: salario mínimo 2026, ENEI, precios MEM, consumo en ralentí y fracciones del valor del tiempo. Llenar `config/cost_params.yaml`.
- Esqueleto del informe con las secciones de Peffers (sección 8.3); copiar el marco de A2 y A3.

**F1. Datos y análisis exploratorio (lun 9 – vie 13 nov)**
- `dataset.py`: malla de 96 franjas, banderas de calidad y variantes del retraso. `context.py`: calendario y lluvia.
- `01_qc_recoleccion.ipynb` y `02_eda_retraso.ipynb` con S1 y la mitad de S2.
- **Congelar la definición del retraso y de los periodos pico/valle el 13-nov.**

**F2. Pipeline de modelos sobre Bogotá (lun 9 – mié 18 nov, en paralelo a F1)**
- `splits.py`, `baseline.py`, `sarima.py`, `gbm.py`, `evaluate.py` y `scripts/run_backtest.py --dataset bogota`.
- Pruebas unitarias de no fuga.
- Medir el tiempo de ajuste de SARIMA con s=96. **Si un ajuste por ruta pasa de 5 min, se activa el fallback el 16-nov.**

**F3. Primer fold en Guatemala, evaluación formativa (sáb 21 – mar 24 nov)**
- Fold 1: entrenar 4–13 nov, probar 16–20 nov.
- Ajuste limitado de hiperparámetros solo en el fold 1.
- `cost.py` v1 aplicado a las predicciones del fold 1.
- **Congelar la configuración el martes 24-nov** (tag `config-frozen`).

**F4. Corte y evaluación sumativa (sáb 28 – dom 29 nov)**
- Sincronizar datos hasta el 27-nov a las 20:50. `panel.parquet` final.
- Fold 2: entrenar 4–20 nov, probar 23–27 nov. Generar las tablas T5–T7 y las figuras F6–F8.

**F5. Costo, escenarios, fuentes y demostración (lun 30-nov – mié 2-dic)**
- Sensibilidad, escenarios de salida, comparación de fuentes, notebook de demo y CLI.

**F6. Redacción y comunicación (lun 30-nov – vie 4-dic, con buffer hasta 11-dic)**
- Borrador completo el miércoles 2-dic. Versión candidata el viernes 4-dic.
- Presentación el sábado 5-dic.
- Holdout opcional S5: correr el sábado 5-dic con la configuración congelada y agregarlo como "evaluación sumativa adicional".
- **Pausar Cloud Scheduler el viernes 4-dic a las 21:00.**

**Checkpoints (todos viernes, 30 min)**

| Fecha | Criterio |
|---|---|
| 6-nov | Recolección estable (≥ 95 % de franjas), Bogotá evaluado, `cost_params.yaml` con al menos 50 % de fuentes |
| 13-nov | Retraso congelado; pipeline completo corriendo en Bogotá (3 modelos, métricas); EDA v1 |
| 20-nov | SARIMA y LightGBM estables; costo v1; métodos redactados al 70 % |
| 27-nov | Fold 1 reportado; configuración congelada; corte ejecutado esa noche |
| 2-dic (miércoles) | Borrador completo con todas las figuras |
| 4-dic | Versión candidata y presentación en borrador |

**Dependencias críticas.** Definición del retraso (13-nov) → features y modelos. Pipeline probado en Bogotá (18-nov) → fold 1 (21-nov) → configuración congelada (24-nov) → fold 2 (28-nov) → costo final y escenarios → discusión. El costo v1 solo depende del HA, así que puede empezar en F1.

---

## 3. Preparación de datos

### 3.1 Variable de retraso

| ID | Definición | Uso |
|---|---|---|
| **D1 (principal)** | `delay_s = duration_s − static_duration_s` (ambos de Google, misma consulta) | Objetivo de los modelos y del costo. Coincide con la separación tiempo esperado/retraso de Wang et al. |
| D2 | `duration_s − p05(duration_s)` por ruta, calculado **solo con el entrenamiento** de cada fold | Robustez si `static_duration_s` resulta inestable |
| D3 | `duration_s(Google) − static_duration_s(TomTom)` | Flujo libre independiente de Google; sirve en la comparación de fuentes |
| TTI | `duration_s / static_duration_s` | Comparar corredores de distinta longitud (métrica secundaria) |

Reglas:
- Comprobar la estabilidad de `static_duration_s` por ruta (CV < 3 %). Si varía por franja, se reporta y se refuerza D2.
- Los retrasos negativos se conservan para modelar y se reporta su frecuencia. En el costo se usa `max(0, D̂)`.
- Unidades: segundos en los modelos y minutos en tablas y figuras.

### 3.2 Control de calidad (`dataset.py` + `01_qc_recoleccion.ipynb`)

- **Malla completa.** Producto cartesiano de días hábiles × 96 franjas × 10 rutas × proveedor. Lo que falte se marca NaN con `qc_missing_reason`: `job_no_corrio`, `request_failed` o `fuera_de_ventana`.
- **Duplicados.** Ya se eliminan; añadir un conteo y reportarlo.
- **Puntualidad.** Calcular `requested_at_utc − slot`; marcar la franja si pasa de 3 min.
- **Cambio de trayecto.** Si `|distance_m − mediana_ruta| / mediana > 3 %`, marcar `qc_route_drift`. Esto detecta que Google cambió de calle pese a los puntos intermedios fijados.
- **Outliers.** Marcar `qc_outlier` si `duration_s > 3 × static_duration_s` o si el retraso supera el p99.5 de la ruta. **No eliminar.** Se cruzan con la bitácora de eventos y se reportan métricas con y sin días atípicos.
- **Criterios.** Día válido si tiene ≥ 90 % de franjas. Completitud global ≥ 98 %. Huecos de ≤ 2 franjas se interpolan **solo para variables de entrada** (lags); el objetivo nunca se imputa y se excluye de la evaluación.

### 3.3 Variables de contexto (`context/` versionado; `scripts/build_context.py`)

| Variable | Fuente | Resolución | Nota |
|---|---|---|---|
| Feriado | Paquete `holidays` (GT) y Código de Trabajo | Día | Constante = 0 en la ventana; se documenta |
| Vacaciones escolares | Calendario escolar MINEDUC 2026 (acuerdo ministerial) | Día | Constante = 1; fundamenta la limitación P18 |
| Fin de semestre universitario (opcional) | Calendarios USAC y privadas | Día | Contextual |
| Día de pago | Regla: el 15 y el último día hábil (si cae en fin de semana, el viernes anterior) | Día | 13-nov y 30-nov |
| Black Friday | 27-nov-2026 | Día | Bandera atípica dentro del fold 2 |
| Lluvia | Open-Meteo *Historical Forecast API* (horaria, sin rezago de días) en 5 puntos, el centroide de cada corredor. Contraste con *Archive* (ERA5) y, si se consigue, con la estación INSIVUMEH zona 13 | Hora → 10 min por forward-fill | Solo se usa la lluvia observada hasta t. Esperar casi ceros (época seca) |
| Precio de combustibles | MEM, precios de referencia semanales (Q/galón; súper, regular, diésel) | Semana | Promedio del periodo para el costo |
| Salario mínimo 2026 | Acuerdo Gubernativo de salarios mínimos 2026 (MINTRAB): actividades no agrícolas, circunscripción económica del departamento de Guatemala, más bonificación incentivo Q250 | Mes → hora | Hora = salario diario / 8 |
| Ingreso laboral promedio | INE, ENEI más reciente, dominio urbano metropolitano | Mes → hora | Divisor: horas efectivas reportadas o 190.7 h/mes |
| Eventos atípicos | `context/eventos_atipicos.csv` (`fecha, hora_ini, hora_fin, corridor_id, tipo, fuente_url, nota`). Fuentes: PMT Guatemala y PMT Mixco, Provial, Emixtra, Prensa Libre, Soy502 | Evento | Revisión diaria; cierre el 28-nov |

---

## 4. Modelos

### 4.1 Estructura temporal común

- Índice de tiempo "laboral": los días hábiles se concatenan con 96 pasos cada uno; noches y fines de semana **no existen** en la serie.
- Variables auxiliares: `slot_idx` (0–95), `dow`, `primer_slot_del_dia` y `horas_desde_obs_previa` (8 h entre días, 56 h entre viernes y lunes).
- **Origen válido de pronóstico.** Un origen t solo se evalúa si t+h cae en el mismo día; con h = 60 min, el último origen es 19:50. Así no se pronostica a través de la noche.

### 4.2 Línea base: promedio histórico (promesa literal "por hora y día de la semana")

- **HA-principal:** media por ruta × dow × hora (16 horas). Es lo que prometen los PDF.
- **HA-franja:** ruta × dow × franja de 10 min (más fina, pero tiene 1–3 obs por celda en el fold 1).
- **HA-pool:** ruta × franja, con todos los días hábiles juntos (más estable con pocos datos).
- Se reportan las tres y se elige una como base oficial **en el fold 1**; recomiendo HA-principal por fidelidad a lo prometido.
- Referencias auxiliares, no prometidas, recomendadas porque a 10–30 min son difíciles de batir: persistencia (`y(t+h) = y(t)`) y naive estacional (misma franja del día hábil anterior).
- El HA no depende del horizonte; se dice explícitamente.

### 4.3 SARIMA (una serie por ruta, 10 modelos)

- **Especificación inicial:** SARIMA(1,0,1)(0,1,1)₉₆ sobre D1.
  - D=1 (diferencia estacional de un día laboral) absorbe el salto noche/fin de semana, porque compara la misma franja del día hábil anterior.
  - Elección por AIC sobre una grilla pequeña (p, q ∈ {0,1,2}; P=0; Q ∈ {0,1}), **solo en el fold 1**.
- **Huecos:** se dejan NaN; el filtro de Kalman de `statsmodels` los maneja de forma nativa.
- **Pronóstico multi-origen:** los parámetros se estiman una vez por fold. Durante la semana de prueba se actualiza el estado con datos nuevos sin reestimar (`results.extend`/`apply`) y se pronostican 1–6 pasos desde cada origen.
- **Fallback** si s=96 es lento o inestable (ajuste > 5 min por ruta o no converge): regresión con errores ARMA(p,q) más términos de Fourier de periodo 96 (K = 4–8, elegido por AIC) más dummies de dow. En statsmodels es `SARIMAX(endog, exog=fourier, order=(p,0,q))`. Una segunda alternativa es restar el perfil HA y modelar el residuo con ARMA. En el informe se llama "SARIMAX con estacionalidad determinística" y se justifica.
- **Diagnóstico:** Ljung-Box de los residuos en el anexo.

### 4.4 Horizontes: 15 min no es múltiplo de 10

- Horizontes nativos: h = 1, 2, 3 y 6 pasos (10, 20, 30 y 60 min). Se reportan los cuatro.
- **15 min.** El objetivo se define como `y(t+15) ≈ [y(t+10) + y(t+20)] / 2`, interpolación lineal del retraso observado. Los modelos directos se entrenan con ese objetivo; SARIMA promedia sus pronósticos a 1 y 2 pasos. Se declara como desviación metodológica menor; la fila de 20 min sirve como cota conservadora.
- **Rechazado:** recolectar cada 5 min, porque duplica el costo y rompe la serie.

### 4.5 LightGBM (gradient boosting)

- **Un modelo global** (10 rutas, `route_id` como categórica) **por horizonte**: estrategia directa con 5 modelos (10, 15, 20, 30 y 60 min). El global se justifica por pocos datos por ruta; un modelo por ruta solo como análisis de robustez si el tiempo alcanza.
- **Features (todas con información ≤ t):**
  - Lags del retraso: t, t−1 … t−6.
  - Diferencias de 1 y 3 pasos.
  - Media y desviación móviles de 3 y 6 pasos.
  - Misma franja del día hábil anterior (lag 96) y del mismo dow de la semana previa (lag 480).
  - **Perfil HA de la franja objetivo** (calculado solo con el entrenamiento).
  - `slot_idx` objetivo, dow, `primer_slot_del_dia`, `horas_desde_obs_previa`.
  - Día de pago, Black Friday.
  - Lluvia de la última hora hasta t.
  - Retraso actual del sentido opuesto y retraso medio de los otros corredores en t (información espacial).
- **Objetivo:** `y(t+h)`. Variante a probar en el fold 1: residuo `y(t+h) − HA(franja_{t+h})`.
- **Hiperparámetros** (unas 11–16 mil filas): `num_leaves` 15–31, `min_data_in_leaf` 40–100, `learning_rate` 0.05, `feature_fraction` 0.8. El número de árboles se fija con early stopping usando el último día del entrenamiento como validación. Grilla de 8–12 combinaciones, solo en el fold 1.

### 4.6 Validación cronológica

| Fold | Entrenamiento | Prueba | Rol FEDS |
|---|---|---|---|
| F1 | 4–13 nov (7.1 días) | 16–20 nov | Formativo: elegir HA oficial, orden SARIMA, hiperparámetros de LightGBM y variante del objetivo |
| F2 | 4–20 nov (12.1 días) | 23–27 nov | **Sumativo principal**, con configuración congelada |
| F3 (opcional) | 4–27 nov | 30-nov – 4-dic | Sumativo adicional si la entrega lo permite |

### 4.7 Métricas y desagregación

- RMSE y MAE, en minutos, por modelo × horizonte, en cuatro niveles: global; por corredor × sentido; por periodo; por día de la semana.
- **Periodos**, definidos con los datos de S1–S2 y congelados el 13-nov. Propuesta inicial: pico AM 06:00–09:00, valle 09:00–16:00, pico PM 16:30–19:30, resto.
- **Skill vs. HA:** `1 − MAE_modelo / MAE_HA`. Más MAE relativo al retraso medio para comparar corredores.
- **Incertidumbre:** intervalos del 95 % por bootstrap por bloques de día (1,000 réplicas).
- **Diebold-Mariano** (corrección de Harvey, pérdida absoluta y cuadrática): opcional, en el anexo, como "medida descriptiva de si la diferencia de error es distinguible de la variabilidad muestral". No se formulan H₀/H₁ del estudio, coherente con A3.
- **Análisis de errores grandes:** los 20 residuos absolutos más grandes de cada modelo se cruzan con la bitácora de eventos, Black Friday y quincenas (cumple P16).

---

## 5. Uso de los datos de Bogotá

**Qué se prepara** (`scripts/prepare_bogota.py` → `data/external/bogota/panel.parquet`):

1. **Evaluar el dataset de la SDM** ("Velocidad Actual en Vía") antes del 8-nov. Criterio de aceptación: 4 o más semanas continuas de días hábiles, resolución de 15 min o menos, 10 o más tramos y longitud del tramo disponible. Si no cumple, se usa METR-LA o PEMS-BAY (5 min, reagregado a 10 min).
2. **Transformarlo al mismo esquema** que Guatemala: elegir 10 tramos (5 vías × 2 sentidos, p. ej. NQS, Av. Boyacá, Calle 26, Autopista Norte, Av. 68), reagregar a 10 min y recortar a días hábiles 05:00–20:50 para reproducir los cortes. Construir un pseudo-retraso: `longitud/velocidad − longitud/p95(velocidad)`.
3. **Usarlo para:**
   - Pruebas de punta a punta de `splits`, modelos, métricas, figuras y tablas.
   - Medir el tiempo de ajuste de SARIMA con s=96.
   - Probar la lógica de huecos.
   - **Simular la escasez:** entrenar con 1, 2 y 3 semanas para anticipar la curva de aprendizaje y decidir pronto si el HA-franja es viable.

**Cómo se evita la contaminación:**
- Columna `dataset ∈ {bogota, guatemala}`. Los notebooks de resultados (04–08) llevan `assert dataset == "guatemala"`.
- Ningún hiperparámetro se transfiere sin revalidarse en el fold 1 de Guatemala. Bogotá solo fija rangos de grilla.
- Las cifras de Bogotá aparecen **solo** en el Anexo B, "Verificación del pipeline", nunca en resultados ni en discusión (cumple P26).

---

## 6. Método de costo (`cost.py`, `config/cost_params.yaml`)

### 6.1 Fórmulas

Notación: ruta r, franja de salida s, día d, retraso predicho D̂ en minutos.

- Horas perdidas por viaje: `H(r,s) = max(0, D̂(r,s)) / 60`
- Trabajador típico, con entrada a las s_m y salida a las s_e: `H_día = H(r_entrada, s_m) + H(r_salida, s_e)`
- Al mes: `H_mes = H_día × N_días` (N = 21 días hábiles; sensibilidad 20–22)
- Valor del tiempo por hora: `VTT = φ × w`, con `w` el salario por hora y `φ` la fracción
- Costo de tiempo: `C_t = H × VTT / ocupación`, con ocupación = 1 (supuesto P15)
- Combustible extra:
  - Método A, principal: `C_f = H × q_ralentí × P_gal`, con `q_ralentí` en galones/h (rango de referencia 0.15–0.30 gal/h para un vehículo de 1.5–2.0 L; documentar la fuente).
  - Método B, sensibilidad: curva de consumo por velocidad, evaluada en la velocidad congestionada (`distancia / duration`) frente a la de flujo libre (`distancia / static`).
- Costo total: `C = C_t + C_f`, con proporción `C_t / C` (responde P21c).
- Se reporta en quetzales por viaje, día y mes, y como % del salario mensual.

Matiz que hay que redactar: los corredores miden 6–13 km, es decir, **un tramo** del viaje al trabajo y no el viaje completo. El costo es "por tramo de corredor". Como extrapolación opcional y declarada, se puede escalar por km.

### 6.2 Escenarios del valor del tiempo

- Base salarial (2 valores): w ∈ {salario mínimo 2026 no agrícola del departamento de Guatemala con bonificación; ingreso laboral promedio de la ENEI, urbano metropolitano}.
- Fracción (3 valores): φ ∈ {0.3, 0.5, 1.0}. 0.3–0.5 es el rango usual para el tiempo de traslado no laboral en las guías de evaluación de proyectos; 1.0 es la cota superior.
- Resultado: **matriz 2 × 3** en la tabla T8.

### 6.3 Sensibilidad

- **Tornado de un factor a la vez** (F9) sobre el costo mensual del trabajador de referencia (p. ej. C3 Aguilar Batres, entrada 07:00 y salida 17:30). Parámetros: w, φ, q_ralentí (±50 %), P_gal (±15 %), N_días (20–22), D̂ (± MAE del modelo a ese horizonte y franja) y método de combustible A vs. B.
- **Umbral de dominancia:** precio del galón o consumo que harían que el combustible igualara al tiempo. Responde de forma robusta "qué componente domina".
- **Opcional:** Monte Carlo con distribuciones triangulares, 10,000 iteraciones; reportar p5–p95.

### 6.4 Escenarios de hora de salida (hipotéticos)

- Para cada ruta, salidas de 05:30 a 09:30 (entrada) y de 15:30 a 19:30 (salida) cada 10 min. Curva de costo vs. hora de salida (F11) y Δ costo de salir 30 min antes o después.
- **Dos modos de decisión:**
  - "Planifico el día anterior": se usa el perfil HA o SARIMA a horizonte largo, sin información de ese día.
  - "Decido 30–60 min antes": se usa LightGBM o SARIMA a h = 30/60.
- Se reportan ambos y se dice que el segundo está limitado a 60 min por diseño.
- **Limitación:** salir antes implica llegar antes (costo de llegada temprana, *schedule delay*), que no se modela. El retraso es "instantáneo" en la franja de salida, no el experimentado durante el viaje.

---

## 7. Comparación entre fuentes (evidencia sobre exactitud y disponibilidad, P2–P3)

**Siempre:**
- `static_duration_s` de Google frente a `noTrafficTravelTimeInSeconds` de TomTom: dispersión, razón media y Bland-Altman. Muestra si ambos coinciden en el flujo libre.
- % de franjas con retraso de TomTom = 0, como evidencia documentada de la falta de tráfico vivo.
- Plausibilidad: razón pico/flujo libre de Google frente a 79/21 min de Ramírez Guzmán (2019), solo en dirección y orden de magnitud.

**Escenario A, Mapbox o HERE con tráfico vivo en Guatemala** (criterio: ≥ 30 % de franjas pico con retraso > 60 s):
- Agregar el proveedor al recolector **sin tocar la geometría** (`PROVIDERS=google,tomtom,mapbox`) desde la fecha de la decisión. La serie será más corta (unos 14 días).
- Revisar la cuota gratuita de cada uno; unas 21,000 solicitudes al mes deberían caber en el plan gratuito de Mapbox.
- Métricas: correlación de Spearman del retraso por franja; acuerdo sobre la hora pico (diferencia de la franja con retraso máximo); κ de Cohen sobre "congestionado" (TTI > 1.3).
- Se reporta como **concordancia** o validez convergente, no como exactitud.

**Escenario B, ninguna fuente alternativa con tráfico vivo:**
- Se reporta como hallazgo: "la disponibilidad de tráfico en vivo en Guatemala depende de un solo proveedor", lo que refuerza el research gap.
- Limitación explícita: sin validación de campo (GPS/aforos) no se puede afirmar exactitud, solo consistencia interna y plausibilidad.

---

## 8. Artefactos finales

### 8.1 Estructura del repositorio

```
src/traffic_gt/analysis/   dataset.py, context.py, features.py, splits.py, evaluate.py, cost.py, demo.py
src/traffic_gt/analysis/models/   baseline.py, sarima.py, gbm.py
scripts/   build_context.py, prepare_bogota.py, run_backtest.py (--dataset --cutoff --fold), make_figures.py
config/    cost_params.yaml (valor, rango, fuente, fecha de consulta)
context/   calendario.csv, eventos_atipicos.csv, lluvia_horaria.parquet (versionados)
notebooks/ 01_qc_recoleccion, 02_eda_retraso, 03_bogota_pipeline, 04_modelos_backtest,
           05_resultados_error, 06_costo_sensibilidad, 07_fuentes_comparacion, 08_demostracion
reports/   figures/*.png, tables/*.csv, informe/, presentacion/
docs/      bitacora_recoleccion.md, decisiones.md
tests/     test_splits_no_leakage.py, test_slot_grid.py, test_cost_formula.py
```

- Añadir un entry point `traffic-gt-costo` en `pyproject.toml`.
- Mantener `analysis` como grupo de dependencias aparte, para que la imagen del recolector no cambie.

### 8.2 Figuras y tablas clave

**Figuras**

| ID | Contenido |
|---|---|
| F1 | Mapa de corredores |
| F2 | Heatmap del retraso mediano (ruta × franja) |
| F3 | Perfiles diarios con banda p10–p90 por corredor y sentido |
| F4 | Completitud de la recolección por día |
| F5 | Flujo libre de Google vs. TomTom |
| F6 | **MAE/RMSE vs. horizonte por modelo** (degradación) |
| F7 | Error por periodo × corredor |
| F8 | Ejemplo de pronóstico de un día (observado vs. 3 modelos) |
| F9 | Tornado |
| F10 | Costo mensual por corredor, apilado tiempo vs. combustible |
| F11 | Costo vs. hora de salida con ±30 min marcados |

**Tablas:** T1 corredores; T2 calidad de datos; T3 variables de contexto; T4 parámetros de costo con fuentes; T5 métricas globales modelo × horizonte con IC; T6 por corredor y sentido; T7 por periodo y skill vs. HA; T8 costo por viaje, día y mes por escenario; T9 concordancia entre fuentes.

### 8.3 Estructura del informe (Peffers et al., 2007)

1. Introducción. Identificación del problema y motivación (A2).
2. Revisión de literatura y research gap (A2/A3).
3. Objetivos de la solución: menor error que la línea base y expresión en horas y costo.
4. Metodología: enfoque, alcance, diseño observacional y longitudinal, DSR, FEDS, instrumento de recolección (no es artefacto), datos y calidad, variable de retraso, modelos, validación, método de costo.
5. Diseño y desarrollo del artefacto: arquitectura de los dos componentes.
6. Demostración: corredor(es) y trabajador típico.
7. Evaluación: resultados predictivos (T5–T7, F6–F8), sensibilidad (F9–F11) y comparación de fuentes.
8. Discusión: las tres preguntas de conocimiento, exaptación (Gregor & Hevner) y limitaciones (periodo, sin validación de campo, tramo vs. viaje completo, una persona por vehículo, tiempo de viaje instantáneo).
9. Conclusiones y comunicación.

Anexos: A, calidad y bitácora; B, verificación del pipeline con Bogotá; C, diagnósticos SARIMA y Diebold-Mariano; D, parámetros y fuentes de costo; E, reproducibilidad.

### 8.4 Indicadores de conocimiento (P21)

- **(a) Predecibilidad:** MAE en minutos y como % del retraso medio en hora pico, skill vs. HA y el coeficiente de variación entre días de la misma franja (variabilidad intrínseca).
- **(b) Degradación:** razón MAE₆₀ / MAE₁₀ por modelo y pendiente de MAE vs. h.
- **(c) Dominancia:** proporción C_t / C en los 6 escenarios y el umbral de precio de combustible.

### 8.5 Demostración del artefacto

- **CLI:** `uv run traffic-gt-costo --ruta c3_aguilar_batres_entrada --salida 07:00 --dow lunes --modo planificado|corto-plazo --escenario base`. Devuelve:
  - retraso predicho con intervalo basado en los cuantiles empíricos del error del fold 2;
  - horas perdidas por viaje, día y mes;
  - costo en Q desglosado en tiempo y combustible;
  - comparación con salir ±30 min.
- **`08_demostracion.ipynb`:** aplica lo mismo a 2 corredores contrastantes y un trabajador típico (entrada + salida). Es la base de la sección 6 del informe y de la demo en la presentación.

---

## 9. Riesgos y contingencias

| Riesgo | Señal | Contingencia |
|---|---|---|
| Fallos de recolección | `status.py` con menos de 90 franjas o alerta de correo | Revisar el mismo día. Las franjas perdidas no se recuperan; se reportan. Si se pierde más de un día, el fold se desplaza a días válidos |
| Cuota o costo de Google | Billing > USD 150 o error 429 | Presupuesto con alerta en GCP de USD 100/150. La cuota de 1,100/día ya protege. No subir la frecuencia |
| Pocos datos (HA-franja ruidoso, SARIMA inestable) | Celdas con menos de 2 obs en el fold 1 | HA-pool o HA-hora como base oficial. Fallback de Fourier en SARIMA. LightGBM global |
| SARIMA s=96 lento | Más de 5 min por ajuste en Bogotá | Fallback decidido el 16-nov |
| Bogotá inservible | No cumple el criterio el 8-nov | METR-LA el 10-nov. Si también falla, datos sintéticos con perfil de doble pico más ruido AR(1), solo para pruebas |
| Mapbox/HERE sin tráfico | Retraso de 0 en la prueba | Escenario B (sección 7); no se pierde nada |
| Black Friday en el fold 2 | Error grande el 27-nov | Reportar métricas con y sin el 27-nov |
| Entrega adelantada (antes del 7-dic) | Aviso del curso | Activar el plan mínimo viable |
| Cambio de rutas por Google | `qc_route_drift` | No regenerar corredores. Marcar y excluir esas franjas de la evaluación |
| Persona del equipo no disponible | Checkpoint incumplido | Cada módulo tiene un "segundo" asignado (sección 10) |

**Plan mínimo viable si la entrega es el lunes 7-dic**

- **Debe tener:**
  - Panel hasta el 27-nov.
  - HA y LightGBM, más SARIMA o su fallback.
  - Folds 1 y 2.
  - Tablas T5–T7 con 10/15/30/60 min.
  - Costo con la matriz 2 × 3, el tornado y un escenario de ±30 min en 2 corredores.
  - Comparación Google–TomTom de flujo libre.
  - Demo en notebook.
  - Informe y presentación.
- **Se elimina:** holdout S5, Diebold-Mariano, Monte Carlo, método B de combustible, LightGBM por ruta, CLI pulida (basta el notebook) y análisis extenso de lluvia.
- **Fechas fijas del plan mínimo:** configuración congelada el 24-nov, resultados el 29-nov, borrador el 2-dic, versión final el 5-dic.

---

## 10. Reparto sugerido (3 personas)

| Rol | Responsable de | Segundo en |
|---|---|---|
| **A: Datos e instrumento** (sugerido: quien montó la infraestructura) | Operación del recolector, QC diario, `dataset.py`, `context.py`, prueba y decisión de Mapbox/HERE, comparación de fuentes (sección 7), anexos de calidad y reproducibilidad, CLI de demo | Modelos (features) |
| **B: Modelos y evaluación** | Preparación de Bogotá, `splits`, baseline, SARIMA, LightGBM, `evaluate.py`, folds, T5–T7, F6–F8, anexo C | Datos (QC) |
| **C: Costo y comunicación** | Investigación de parámetros económicos, `cost.py`, sensibilidad, escenarios de salida, F9–F11 y T8, integración del informe (Peffers), presentación, coordinación de la bitácora de eventos | Evaluación (redacción de resultados) |

- **Compartido:** la bitácora de eventos atípicos se revisa por turnos diarios (lunes/jueves A, martes/viernes B, miércoles C).
- **Revisión cruzada:** cada notebook de resultados lo revisa alguien que no lo escribió antes del checkpoint del 2-dic, incluyendo la búsqueda de lenguaje causal.

---