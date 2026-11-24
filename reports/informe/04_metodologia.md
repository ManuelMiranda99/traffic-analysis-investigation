# 4. Metodología

> Fuente: A3 (enfoque, alcance, diseño, temporalidad, DSR) + plan maestro (secciones 3, 4 y 6) + `docs/decisiones.md`.
> Pasar a tiempo pasado al cierre. Cada desviación frente a A3 se declara (p. ej. D-07, horizonte de 15 min).

## 4.1 Enfoque de investigación

**[A3]** Para definir el enfoque, se responden cuatro decisiones metodológicas clave (Creswell, 2019):

- **Qué evidencia necesitamos:** tiempos de viaje por corredor y franja horaria, errores de predicción y horas y costo estimados. Todo es numérico y comparable.
- **De dónde provendrá:** de la capa de tráfico o API de Google, como en Pramanik et al. (2020) y Zafar y Ul Haq (2020).
- **Qué comparaciones habrá:** modelos de predicción contra un modelo base, por zona y horario.
- **Qué conclusiones podemos defender:** sobre el desempeño predictivo y el retraso estimado, no sobre sus causas.

Es cuantitativo porque la pregunta pide medir retraso y comparar métricas de error. Un enfoque cualitativo (percepciones) no lo permite, y las percepciones ya están cubiertas por Ramírez Guzmán y Hernández Schaad (2019). No es mixto, porque no hay una razón para integrar evidencia cualitativa; un enfoque mixto requiere una razón explícita para integrar ambos tipos de evidencia, y no se justifica solo porque el estudio contenga números y texto (Creswell, 2009).

## 4.2 Alcance

**[A3]**

- **Descriptivo:** caracterizar los tiempos de viaje y el retraso por corredor, día laborable y franja horaria. Responde "¿cuánto?" y "¿con qué frecuencia?". [P10]
- **Correlacional:** relacionar variables como hora, día, corredor y calendario con el retraso. [P11]
- **Predictivo:** evaluar qué tan bien se anticipa el retraso.

No es explicativo. Predecir y explicar son objetivos distintos: un modelo puede anticipar bien un fenómeno sin identificar sus causas, y su sofisticación no permite atribuir causalidad (Shmueli, 2010). Por eso se usa "se asocia con" y "predice", nunca "causa" ni "efecto de".

**Fuera de alcance:** causas del tráfico, evaluación de políticas como escalonar horarios, fines de semana, otras ciudades, productividad y bienestar. El costo por trabajador es una estimación derivada del retraso predicho, no un resultado contrastado. [P26]

## 4.3 Diseño de investigación

**[A3]** El estudio tiene un diseño **observacional**. No se interviene deliberadamente sobre el tráfico: los tiempos de viaje con tráfico se registran tal como ocurren en corredores de la Ciudad de Guatemala, sin modificar rutas, horarios de salida, semáforos ni el comportamiento de los conductores, mediante consultas automatizadas a la API de rutas de Google a intervalos fijos y sobre los mismos tramos (Creswell, 2009). Al no existir una intervención, tampoco hay grupos experimentales ni asignación aleatoria a definir.

La ausencia de un experimento no impide comparar. El estudio contrasta varios modelos de predicción sobre los mismos datos: un promedio histórico como línea base, un modelo SARIMA y un modelo de gradient boosting. Esa comparación constituye una evaluación computacional y no un diseño experimental. Por la misma razón, el análisis de escenarios de hora de salida, como estimar el costo de salir treinta minutos antes, se realiza sobre las predicciones del modelo y se reporta como el costo estimado de un escenario hipotético, no como el efecto de cambiar el horario. [P14]

Como en todo diseño observacional, el control de explicaciones alternativas es parcial: no proviene de la asignación, sino del registro de los factores que pueden alterar el tráfico. Por ello se registran el día, la hora, los feriados, el calendario escolar y, cuando es posible, la lluvia, y se documentan eventos atípicos como accidentes, cierres viales o manifestaciones. Estas variables se incorporan a los modelos o sirven para interpretar los errores grandes de predicción. [P16]

## 4.4 Temporalidad

**[A3]** El estudio tiene una temporalidad **longitudinal**. Las mismas unidades de análisis, cada corredor en cada sentido, se miden cada diez minutos durante varias semanas, lo que aproxima el diseño a un estudio de panel (Hernández-Sampieri & Mendoza, 2018). Los modelos utilizan el comportamiento pasado del retraso y variables de calendario para anticipar el retraso a 10, 15, 20, 30 y 60 minutos, y su evaluación respeta el orden cronológico: se entrenan con semanas anteriores y se prueban con semanas posteriores, sin particiones aleatorias. La estimación del costo hereda esta estructura, ya que se calcula por viaje, día y mes a partir de la misma serie.

La ventana de observación impone una limitación: la recolección ocurre en noviembre, durante las vacaciones escolares y el inicio de la temporada de fin de año, cuando el tráfico no representa un día laboral típico, y el número de semanas disponibles es reducido. [P18]

## 4.5 Design Science Research y evaluación FEDS

**[A3]** El aporte principal del proyecto es un artefacto, por lo que el estudio se enmarca en Design Science Research (Hevner et al., 2004). El artefacto integra dos componentes: (1) un modelo de predicción del retraso por congestión en corredores de la Ciudad de Guatemala, construido con tiempos de viaje obtenidos de Google, y (2) un método que traduce ese retraso predicho en horas perdidas y costo estimado por trabajador según su hora de salida, bajo el supuesto de una persona por vehículo. El recolector automatizado de datos no forma parte del artefacto; es el instrumento que genera la evidencia con la que se construye y evalúa. [P23]

El desarrollo sigue las seis actividades de Peffers et al. (2007): identificación del problema (capítulos 1–2), objetivos de la solución (capítulo 3), diseño y desarrollo (capítulo 5), demostración (capítulo 6), evaluación (capítulo 7) y comunicación (capítulo 9 y presentación). [P19]

De acuerdo con FEDS (Venable et al., 2016), la evaluación es principalmente **artificial**, basada en datos históricos y métricas, con ciclos **formativos** durante el desarrollo (fold 1) y una evaluación **sumativa** al final (fold 2, con la configuración congelada el 24-nov). La evaluación naturalista, que verificaría si los trabajadores cambian sus decisiones a partir del artefacto, queda fuera del alcance. [P20]

## 4.6 Instrumento de recolección

Los tiempos de viaje se obtuvieron con un recolector automatizado que consulta la API de rutas de Google (*Routes API*, método `computeRoutes` con preferencia `TRAFFIC_AWARE`). Cada consulta devuelve la duración del trayecto con el tráfico del momento (`duration`) y la duración sin tráfico que el mismo proveedor estima para ese trayecto (`staticDuration`), además de la distancia recorrida. Google fue la fuente principal porque es la única de las evaluadas con información de tráfico en vivo consistente para Guatemala y porque es la fuente prometida en el planteamiento del estudio (D-01). [P23]

**Corredores.** Se seleccionaron cinco corredores de acceso a la ciudad, cada uno en dos sentidos (entrada a la ciudad en la mañana y salida en la tarde), para un total de diez rutas (Tabla **T1**, Figura **F1**): Calzada Roosevelt (5.8–6.4 km), Carretera a El Salvador (13.1–13.3 km), Calzada Aguilar Batres (8.6–8.7 km), Avenida Petapa (10.3–10.7 km) y CA-9 Norte o Ruta al Atlántico (11.5–12.7 km). Para que el proveedor no cambiara de trayecto entre consultas, cada ruta se fijó con tres puntos intermedios con rumbo; sin ellos, Google desviaba algunas salidas por vías alternas. La geometría se fijó antes de iniciar la recolección y no se modificó durante ella (D-02).

**Frecuencia y ventana.** El recolector se ejecutó cada diez minutos, de lunes a viernes, entre las 05:00 y las 20:50 hora de Guatemala, lo que produce 96 franjas por ruta y día hábil (D-03). La recolección comenzó el 4 de noviembre de 2026 y el corte para el análisis fue el 27 de noviembre a las 20:50. > TODO (F4): número final de días hábiles y de consultas.

**Fuentes complementarias.** Se consultaron otros tres proveedores con la misma geometría [P2]:

- *TomTom* no ofrece tráfico en vivo en Guatemala (su retraso fue siempre cero), por lo que se conservó solo como estimación independiente del tiempo en flujo libre (D-04).
- *Mapbox* (`driving-traffic`) sí reporta congestión, aunque menor que la de Google, y no expone un tiempo en flujo libre. Se incorporó desde la noche del 4 de noviembre para medir la concordancia entre fuentes (D-06).
- *HERE* se descartó porque no devolvió información de tráfico para la ciudad (D-05).

**Infraestructura.** El recolector corre como un trabajo de Cloud Run activado por Cloud Scheduler y guarda la respuesta cruda de cada consulta en Cloud Storage. Las llaves de acceso viven en Secret Manager. Para controlar el gasto se fijó una cuota diaria de 1,100 solicitudes a la API de Google (el recolector usa 960) y una alerta por correo ante errores (D-10).

## 4.7 Datos y control de calidad

Las respuestas crudas se transformaron en un panel con una fila por ruta y franja de diez minutos de cada día hábil. El panel incluye todas las combinaciones de ruta × día × franja; cuando falta una observación, la fila queda con valor faltante explícito y un motivo (`qc_missing_reason`: el trabajo no corrió, la consulta falló o la franja es anterior al inicio de la recolección). [P1]

Sobre ese panel se calcularon tres banderas de calidad:

- `qc_route_drift`: la distancia recorrida difiere más de 3 % de la mediana de la ruta, señal de que el proveedor tomó otro trayecto.
- `qc_outlier`: la duración supera tres veces el flujo libre o el percentil 99.5 de la ruta.
- `qc_late`: la consulta salió más de tres minutos después del inicio de la franja.

Las banderas **no eliminan datos** (D-15). En la Carretera a El Salvador, `qc_outlier` marcó franjas con hasta 4.5 veces el tiempo en flujo libre que, al revisarlas, correspondían a congestión real; eliminarlas habría borrado justamente el fenómeno que se estudia. Las franjas marcadas se revisaron contra la bitácora de eventos y se reportan en la Tabla **T2**. La bandera de desvío sí se usó para filtrar la comparación entre fuentes, porque Mapbox se apartó de la geometría fijada en la Carretera a El Salvador y en la Avenida Petapa; Google y TomTom no presentaron desvíos.

Se definieron dos criterios de suficiencia: un día es válido si tiene al menos el 90 % de sus franjas, y la completitud global debe ser de al menos 98 %. Entre el 5 y el 20 de noviembre (12 días hábiles completos) Google tuvo el 100 % de las franjas con dato, sin consultas fallidas. El 4 de noviembre tuvo solo 13 franjas porque la recolección empezó a las 18:50. > TODO (F4): completitud final al corte, por proveedor (Tabla **T2**, Figura **F4**).

Para el modelado se construyó un único conjunto de datos (D-19) con una fila por ruta × franja: el retraso de Google como variable objetivo, el flujo libre de TomTom, las variables de Mapbox para concordancia, el calendario, la lluvia y las banderas de eventos. Los rezagos, promedios móviles y perfiles históricos **no** se guardan en ese archivo, sino que se calculan dentro de cada partición de validación para no filtrar información del periodo de prueba. El diccionario de variables está en el Anexo A.

## 4.8 Variable de retraso

La variable principal es el **retraso D1**, definido como la diferencia, en la misma consulta, entre la duración con tráfico y la duración sin tráfico que estima Google [P24]:

$$D1_{r,t} = \text{duration}_{r,t} - \text{staticDuration}_{r,t}$$

donde *r* es la ruta y *t* la franja. Esta definición separa el tiempo que tomaría el trayecto sin congestión del tiempo adicional atribuible a las condiciones del momento, de forma análoga a Wang et al. (2019). La definición se congeló el 13 de noviembre (D-20).

El retraso se modela **sin recortar**. Entre el 5 y el 20 de noviembre, el 15 % de las franjas tuvo retraso negativo, es decir, un trayecto más rápido que la referencia sin tráfico del proveedor, sobre todo de noche y en sentidos sin congestión. Recortarlo a cero sesgaría los modelos hacia arriba; por eso el truncamiento `max(0, ·)` se aplica solo al calcular horas perdidas y costo (sección 4.12). También se reporta el índice de tiempo de viaje, $TTI = \text{duration}/\text{staticDuration}$.

Como análisis de sensibilidad se usa **D3**, la duración de Google menos el flujo libre estimado por TomTom, solo en las ocho rutas donde ambos proveedores recorren trayectos de longitud similar (diferencia menor al 5 %). Se excluyen la salida de la Calzada Roosevelt y la entrada de la Aguilar Batres, donde TomTom recorre otro trayecto (+16.5 % y +18.4 % de distancia). Una tercera definición (D2, duración menos el percentil 5 de la ruta en el entrenamiento) se consideró y se descartó como principal porque depende del periodo de entrenamiento.

**Periodos del día.** A partir del análisis exploratorio (5–12 nov) se definieron como pico las medias horas en que la mediana del retraso del sentido dominante alcanza al menos el 75 % de su máximo (D-21): **pico de la mañana** 06:00–10:59, **valle** 11:00–15:59, **pico de la tarde** 16:00–18:59 y **resto** (05:00–05:59 y 19:00–20:50). Estos periodos se usan para desagregar el error y el costo.

## 4.9 Variables de contexto

Para cada día y franja se registraron variables de calendario y de condiciones que pueden asociarse con el retraso (Tabla **T3**) [P16]:

- *Calendario:* día de la semana; días de pago (13 y 30 de noviembre; el 15 cayó domingo); Black Friday (27 de noviembre); feriados (ninguno en la ventana) y vacaciones escolares (todo el periodo, por lo que no varía y se reporta como limitación).
- *Lluvia:* precipitación por corredor del archivo de Open-Meteo, en la celda más cercana al centroide de cada corredor (grilla de ~9 km). Para cada franja se usa la lluvia acumulada de la última hora completa anterior, de modo que no se usa información futura (D-16).
- *Eventos atípicos:* bitácora construida con revisión de noticias de medios guatemaltecos y fuentes oficiales (PMT, Provial, municipalidades), con fecha, ventana horaria, corredor, sentido, tipo, severidad, confianza y fuente (`context/eventos_atipicos.csv`, Anexo C). Cada evento requiere al menos una nota con URL cuya fecha coincida. La columna `origen_hora` indica si la ventana horaria proviene de la noticia o tuvo que deducirse de los datos (D-18).

Los eventos se usaron de dos maneras (D-18). Los **programados**, que se conocen antes del pronóstico (cierres por obra y eventos masivos anunciados, como las obras del AeroMetro en el bulevar Liberación), entran a LightGBM como variable `evento_programado`, y el modelo se reporta con y sin ella. Los **imprevistos** (accidentes, ataques armados, vehículos averiados) no son variable del modelo, porque se conocen solo después del hecho; se usan para evaluar el error con y sin las franjas afectadas y para interpretar los errores más grandes. Entre el 5 y el 20 de noviembre, el 17 % de las franjas tuvo algún evento registrado y el 9 % un evento programado. La bitácora tiene un sesgo de cobertura: un evento que los medios no reportaron no aparece.

La lluvia no entró como variable de los modelos: su correlación con el retraso fue de 0.05 y su disponibilidad del 57 % de las franjas (D-24). Se usa en el análisis descriptivo.

## 4.10 Modelos

Se compararon tres familias de modelos, más varias referencias, todos con la misma variable objetivo (D1) y los mismos datos [P4–P6].

**Línea base: promedio histórico (HA).** Para cada ruta, día de la semana y hora, el pronóstico es el promedio del retraso observado en los días de entrenamiento (D-17). Es la línea base prometida y la referencia del *skill*. Como referencias adicionales se reportan el HA por franja de diez minutos, el HA agrupado sin distinguir día de la semana (HA-pool), la persistencia (el último valor observado) y el ingenuo estacional (el mismo momento del día hábil anterior).

**SARIMA.** Un modelo por ruta sobre la serie concatenada de días hábiles, con periodo estacional de 96 franjas (un día):

$$\text{SARIMA}(1,0,1)(0,1,1)_{96}$$

La diferencia estacional captura el perfil diario y el componente ARMA, la dinámica de corto plazo. El orden no estacional se eligió por AIC total en el entrenamiento del fold 1 entre cuatro candidatos (D-24); el modelo convergió en las diez rutas con unos 28 s de ajuste por ruta. Se evaluó como alternativa un ARMA(1,1) con términos de Fourier, que aplanó los picos y perdió a 30–60 minutos, por lo que quedó solo como respaldo (D-23). Los pronósticos desde cada franja se obtuvieron filtrando la serie con los parámetros estimados en el entrenamiento, sin reestimar.

**LightGBM.** Un modelo global para las diez rutas (la ruta como variable categórica) y un modelo directo por horizonte. Las variables, todas con información disponible en el momento del pronóstico, son:

- retraso actual y seis rezagos (hasta una hora atrás), diferencias de 1 y 3 pasos, medias y desviaciones móviles de 3 y 6 franjas;
- el retraso del día hábil anterior en la franja de origen y en la franja objetivo, y el del mismo día de la semana anterior en la franja objetivo;
- perfiles históricos de la franja objetivo (HA por día y hora, por día y franja, y agrupado), calculados en el entrenamiento **excluyendo el propio día** para no incluir el valor que se quiere predecir (D-14);
- franja, día de la semana, ruta, día de pago y, en la versión con eventos, `evento_programado`.

El objetivo es el retraso en nivel; la variante que modela el residuo frente al HA rindió peor a 15–30 minutos en el fold 1. El número de árboles se fija con parada temprana usando el último día de entrenamiento como validación, y luego se reentrena con todo el entrenamiento. Los hiperparámetros (15 hojas, mínimo 60 observaciones por hoja, tasa de aprendizaje 0.05) se mantuvieron tras comparar 12 combinaciones en el fold 1, porque la mejor alternativa difería en menos de 0.01 minutos de MAE (D-24).

**Regresión sin rezagos.** Como referencia sugerida en el curso se agregaron dos regresiones que solo usan variables conocidas de antemano (ruta, hora, día de la semana, día de pago y eventos programados): una regresión Ridge con interacciones ruta × hora y ruta × día, y un LightGBM con esas mismas variables (D-22). Su comparación con LightGBM con rezagos mide cuánto aporta el componente de serie de tiempo.

## 4.11 Validación y métricas

La evaluación respeta el orden cronológico, sin particiones aleatorias [P7, P8, P17]. Se usaron dos particiones con ventana de entrenamiento creciente:

| Partición | Entrenamiento | Prueba | Uso |
|---|---|---|---|
| Fold 1 (formativo) | 4–13 nov (8 días hábiles) | 16–20 nov | elegir la configuración de los modelos |
| Fold 2 (sumativo) | 4–20 nov | 23–27 nov | evaluación final, con la configuración congelada |

La configuración (modelos, órdenes, hiperparámetros, variables, horizontes y métricas) se congeló el 24 de noviembre, antes de examinar los datos del fold 2, y quedó registrada en el repositorio con la etiqueta `config-frozen` (D-24). Esa separación es la que permite tratar al fold 2 como una evaluación fuera de muestra y corresponde al ciclo formativo–sumativo de FEDS (sección 4.5).

**Horizontes.** Se pronosticó el retraso a 10, 20, 30 y 60 minutos desde cada franja del día. Como la serie es de diez minutos, el horizonte de 15 minutos prometido en el planteamiento se obtuvo como el promedio de los valores a +10 y +20 minutos, tanto en el objetivo como en el pronóstico; se declara como una desviación metodológica menor (D-07). Los pronósticos no cruzan días: a última hora de la tarde solo se evalúan los horizontes que caen dentro de la ventana de recolección.

**Métricas.** Para cada modelo y horizonte se calcularon el error absoluto medio (MAE) y la raíz del error cuadrático medio (RMSE), en minutos, desagregados por corredor, sentido y periodo del día. La mejora frente a la línea base se expresa como *skill*:

$$\text{skill} = 1 - \frac{MAE_{\text{modelo}}}{MAE_{HA}}$$

donde 0 equivale al HA y valores positivos indican una mejora. La incertidumbre se cuantificó con intervalos de confianza al 95 % por *bootstrap* por bloques de día (1,000 remuestreos de días completos, para respetar la dependencia dentro del día). El estudio no plantea hipótesis nula ni pruebas de significancia: los intervalos describen la precisión de las métricas. Adicionalmente, el error se reporta con y sin las franjas afectadas por eventos atípicos, solo en los días con la bitácora revisada.

## 4.12 Método de costo

El retraso predicho se tradujo en horas perdidas y en costo con un método explícito y reproducible (`config/cost_params.yaml`, `src/traffic_gt/analysis/cost.py`) [P12, P13, P15, P25]. Para la ruta *r* y la franja de salida *s*:

- Horas perdidas por viaje: $H_{r,s} = \max(0, \hat{D}_{r,s}) / 60$, con $\hat{D}$ el retraso predicho en minutos.
- Horas por día de un trabajador típico que entra a la ciudad a la hora $s_m$ y sale a la hora $s_e$ por el mismo corredor: $H_{\text{día}} = H_{\text{entrada}, s_m} + H_{\text{salida}, s_e}$.
- Horas por mes: $H_{\text{mes}} = H_{\text{día}} \times N$, con $N = 21$ días hábiles (sensibilidad 20–22).
- Costo del tiempo: $C_t = H \times \varphi \times w / o$, con $w$ el salario por hora, $\varphi$ la fracción del salario con que se valora el tiempo de traslado y $o$ la ocupación del vehículo ($o = 1$, supuesto declarado).
- Costo de combustible (método principal): $C_f = H \times q \times P$, con $q$ el consumo en ralentí en galones por hora y $P$ el precio del galón.
- Costo total: $C = C_t + C_f$, también como proporción del salario mensual y con la participación del tiempo, $C_t / C$.

El costo se reporta **por tramo de corredor** (D-08): los corredores miden de 6 a 13 km y no se conoce el origen ni el destino real de quienes los recorren, así que el resultado es el costo del retraso en ese tramo y no el del viaje completo al trabajo.

**Parámetros** (Tabla **T4**; D-12):

| Parámetro | Valor base | Rango de sensibilidad | Fuente |
|---|---|---|---|
| Salario por hora, base 1 | Q22.30 (mínimo no agrícola 2026, CE1, + bonificación: Q4,252.28 / 190.67 h) | 173–208 h/mes | Acuerdo Gubernativo 256-2025 |
| Salario por hora, base 2 | Q20.46 (ingreso laboral promedio urbano metropolitano: Q3,901 / 190.67 h) | — | INE, ENEI 2025 |
| Fracción del valor del tiempo | 0.5 | 0.3 / 0.5 / 1.0 | Waters (1996); US DOT (2016) |
| Consumo en ralentí | 0.24 gal/h | 0.16–0.32 | Argonne National Laboratory |
| Precio del galón | Q30.69 (regular, 2-nov) | Q30.69–35.64 | MEM, precios de referencia |
| Días hábiles por mes | 21 | 20–22 | — |
| Ocupación | 1 persona por vehículo | — | supuesto del estudio |

Las dos bases salariales y las tres fracciones forman una **matriz de 2 × 3 escenarios** (Tabla T8). El consumo en ralentí es una estimación conservadora del combustible extra, porque el tráfico de arranque y frenado consume más que el ralentí puro. > TODO (F4): reemplazar el precio base por el promedio de los precios de referencia de la capital del 4 al 27-nov y verificar el salario mínimo y la ENEI en fuente primaria (D-13). > TODO (F5): método B de combustible (curva de consumo por velocidad) como sensibilidad, tornado de un factor a la vez y escenarios de hora de salida (plan, 6.3–6.4).

Las fórmulas se verificaron con casos calculados a mano en pruebas automatizadas (`tests/test_cost_formula.py`).

## 4.13 Consideraciones éticas y uso de datos

El estudio no recolectó datos personales: las fuentes son tiempos de viaje agregados que los proveedores comerciales calculan a partir de su propia información, y las consultas se hicieron sobre trayectos fijos, sin seguimiento de personas ni vehículos. Los datos se usaron conforme a los términos de cada plataforma; por los términos de Google Maps Platform, el conjunto de datos no se publica abiertamente y se compartió con acceso restringido para fines de evaluación académica. Las llaves de acceso se guardaron en un gestor de secretos y nunca en el repositorio. El costo de la recolección se controló con cuotas diarias y alertas (D-10). > TODO (F6): costo total de la recolección en dólares.

Las estimaciones de costo describen un escenario con supuestos explícitos (una persona por vehículo, valor del tiempo como fracción del salario) y no deben leerse como el costo observado de personas concretas ni como el efecto de una política de horarios.
