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

**[A3]** El estudio tiene una temporalidad **longitudinal**. Las mismas unidades de análisis, cada corredor en cada sentido, se miden cada diez minutos durante varias semanas, lo que aproxima el diseño a un estudio de panel (Hernández-Sampieri & Mendoza, 2018). Los modelos utilizan el comportamiento pasado del retraso y variables de calendario para anticipar los siguientes 15, 30 y 60 minutos, y su evaluación respeta el orden cronológico: se entrenan con semanas anteriores y se prueban con semanas posteriores, sin particiones aleatorias. La estimación del costo hereda esta estructura, ya que se calcula por viaje, día y mes a partir de la misma serie.

La ventana de observación impone una limitación: la recolección ocurre en noviembre, durante las vacaciones escolares y el inicio de la temporada de fin de año, cuando el tráfico no representa un día laboral típico, y el número de semanas disponibles es reducido. [P18]

## 4.5 Design Science Research y evaluación FEDS

**[A3]** El aporte principal del proyecto es un artefacto, por lo que el estudio se enmarca en Design Science Research (Hevner et al., 2004). El artefacto integra dos componentes: (1) un modelo de predicción del retraso por congestión en corredores de la Ciudad de Guatemala, construido con tiempos de viaje obtenidos de Google, y (2) un método que traduce ese retraso predicho en horas perdidas y costo estimado por trabajador según su hora de salida, bajo el supuesto de una persona por vehículo. El recolector automatizado de datos no forma parte del artefacto; es el instrumento que genera la evidencia con la que se construye y evalúa. [P23]

El desarrollo sigue las seis actividades de Peffers et al. (2007): identificación del problema (capítulos 1–2), objetivos de la solución (capítulo 3), diseño y desarrollo (capítulo 5), demostración (capítulo 6), evaluación (capítulo 7) y comunicación (capítulo 9 y presentación). [P19]

De acuerdo con FEDS (Venable et al., 2016), la evaluación es principalmente **artificial**, basada en datos históricos y métricas, con ciclos **formativos** durante el desarrollo (fold 1) y una evaluación **sumativa** al final (fold 2, con la configuración congelada el 24-nov). La evaluación naturalista, que verificaría si los trabajadores cambian sus decisiones a partir del artefacto, queda fuera del alcance. [P20]

## 4.6 Instrumento de recolección

> TODO: describir el instrumento [P23]. Datos disponibles en `README.md`, `docs/decisiones.md` (D-01 a D-06, D-10) y `config/corridors.json`.
> - Google Routes API (`computeRoutes`, `TRAFFIC_AWARE`): `duration` y `staticDuration`.
> - 5 corredores × 2 sentidos (Tabla **T1**, Figura **F1**): Roosevelt, CES, Aguilar Batres, Petapa, CA-9 Norte; 3 puntos intermedios con rumbo para fijar el trayecto.
> - Cada 10 min, lun-vie 05:00-20:50 (96 franjas/día), del 4-nov al 27-nov (corte).
> - Fuentes complementarias: TomTom (solo flujo libre; sin tráfico en vivo en Guatemala), Mapbox (`driving-traffic`; concordancia y variables adicionales). HERE descartado. [P2]
> - Infraestructura: Cloud Run Job + Cloud Scheduler + Cloud Storage; cuota diaria y alertas.

## 4.7 Datos y control de calidad

> TODO (F1): malla completa ruta × día × franja; banderas `qc_missing_reason`, `qc_route_drift`, `qc_outlier`; criterios (día válido ≥ 90 % de franjas; completitud global ≥ 98 %). Tabla **T2** y Figura **F4**. [P1]

## 4.8 Variable de retraso

> TODO (congelar el 13-nov) [P24]:
> - **D1 (principal):** retraso = `duration` − `staticDuration` (Google, misma consulta). Separa el tiempo esperado del retraso, como Wang et al. (2019).
> - **D2 (robustez):** `duration` − p05 de `duration` por ruta, calculado solo con entrenamiento.
> - **D3 (fuentes):** `duration` de Google − flujo libre de TomTom.
> - **TTI:** `duration / staticDuration`.
> - Periodos: pico mañana, valle, pico tarde (definir con el EDA).

## 4.9 Variables de contexto

> TODO (F1): Tabla **T3**. Feriados (ninguno en la ventana), vacaciones escolares (todo el periodo), días de pago (13 y 30-nov), Black Friday (27-nov), lluvia (Open-Meteo), eventos atípicos (`context/eventos_atipicos.csv`, revisión diaria de noticias). [P16]

## 4.10 Modelos

> TODO (F2): [P4–P6]
> - **Línea base:** promedio histórico por ruta × día de la semana × hora (promesa de A3) y variantes por franja.
> - **SARIMA:** un modelo por ruta, (1,0,1)(0,1,1) con periodo 96; fallback con términos de Fourier si no converge (decisión del 16-nov).
> - **LightGBM:** modelo global, directo por horizonte; rezagos, medias móviles, perfil histórico, calendario, variables de Mapbox con información ≤ t.

## 4.11 Validación y métricas

> TODO (F2): [P7, P8, P17]
> - Folds semanales con ventana creciente; fold 1 formativo, fold 2 sumativo.
> - Horizontes 10, 20, 30 y 60 min; **15 min por interpolación** (promedio de +10 y +20; desviación declarada, D-07).
> - MAE y RMSE por modelo × horizonte × corredor × sentido × periodo; skill frente al promedio histórico; intervalos por bootstrap por bloques de día (cuantificación de incertidumbre, sin H₀/H₁).

## 4.12 Método de costo

> TODO (F3): fórmulas y parámetros [P12, P13, P15, P25]. Fuente: `config/cost_params.yaml` y D-12. Tabla **T4**.
>
> - H_viaje = max(0, retraso predicho) / 60 [horas]
> - Costo del tiempo = H × fracción del valor del tiempo × salario por hora / ocupación (ocupación = 1)
> - Costo de combustible = H × consumo en congestión (gal/h) × precio del galón
> - Por viaje, día (entrada + salida) y mes (21 días hábiles); **por tramo de corredor** (D-08).
> - Escenarios: 2 bases salariales (mínimo + bonificación; promedio ENEI) × 3 fracciones (0.3 / 0.5 / 1.0).

## 4.13 Consideraciones éticas y uso de datos

> TODO: datos agregados de proveedores comerciales (sin datos personales); términos de uso de cada API; llaves en Secret Manager; costo de la recolección.
