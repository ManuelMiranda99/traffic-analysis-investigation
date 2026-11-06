# 3. Pregunta, objetivos y objetivos de la solución

> Actividad de Peffers: **definición de los objetivos de la solución**. Fuente: A3.

## 3.1 Pregunta de investigación

**[A3]** ¿Qué tan bien los datos de Google permiten predecir el retraso por congestión en días laborales, por zona y horario, en la Ciudad de Guatemala, y cómo puede traducirse ese retraso en horas perdidas y costo estimado por trabajador?

## 3.2 Objetivo general

**[A3]** Evaluar la capacidad de los datos de Google para medir y predecir el retraso por congestión en días laborales, por zona y horario, en la Ciudad de Guatemala, y convertir el retraso estimado en horas perdidas y costo por trabajador.

## 3.3 Objetivos específicos

**[A3]**

1. **OE1.** Construir una serie temporal de tiempos de viaje y retraso por congestión en días laborales, por corredor y franja horaria, a partir de la API de rutas de Google, complementada con otras fuentes de datos de tráfico de acceso abierto cuando estén disponibles. [P1, P2]
2. **OE2.** Desarrollar y comparar modelos de predicción del retraso por congestión frente a un modelo base de promedio histórico, mediante validación cronológica y las métricas RMSE y MAE por horizonte de predicción. [P4–P9]
3. **OE3.** Formular un método de cálculo que traduzca el retraso predicho en horas perdidas y costo estimado por trabajador, y evaluar su sensibilidad ante distintos valores asignados al tiempo. [P12–P15]

## 3.4 Hipótesis

**[A3]** Este estudio no formula hipótesis estadísticas. Aunque la literatura coincide en que el tráfico de días laborales es más difícil de predecir (Pramanik et al., 2020; Zafar & Ul Haq, 2020), no existe evidencia previa suficiente para anticipar qué modelo superará a otro en la Ciudad de Guatemala, ni la exactitud de los datos de Google en este contexto. El estudio es descriptivo-predictivo y se guía por la pregunta de investigación; los resultados se evalúan con métricas de error (RMSE, MAE) frente a un modelo base, sin contraste de H₀/H₁. [P17]

## 3.5 Objetivos de la solución (criterios del artefacto)

**[A3]** El objetivo de la solución consiste en predecir el retraso con menor error que una línea base y expresar el resultado en horas y costo por trabajador.

> TODO: convertirlo en criterios verificables:
> - **Exactitud:** MAE y RMSE a 15, 30 y 60 min menores que el promedio histórico por hora y día de la semana (skill > 0), por corredor, sentido y periodo.
> - **Utilidad:** salida en minutos de retraso, horas perdidas y quetzales por viaje, día y mes, para una hora de salida dada.
> - **Transparencia:** parámetros de costo con fuente y rango (`config/cost_params.yaml`); sensibilidad ante el valor del tiempo.
> - **Reproducibilidad:** la demostración corre de punta a punta desde el repositorio [P19].
