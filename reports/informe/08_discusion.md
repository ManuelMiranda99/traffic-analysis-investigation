# 8. Discusión

> Fase F6 (3-dic).

## 8.1 Respuesta a las preguntas de conocimiento [P21]

> TODO: un párrafo por pregunta, cada uno con un número y su intervalo:
> - **(a) ¿Qué tan predecible es el retraso?** MAE en minutos y como % del retraso medio en hora pico; skill frente al promedio histórico; variabilidad entre días de la misma franja.
> - **(b) ¿Cuánto se degrada con el horizonte?** Razón MAE₆₀ / MAE₁₀ por modelo y pendiente.
> - **(c) ¿Qué domina el costo, el tiempo o el combustible?** Proporción del costo del tiempo en los 6 escenarios. Hallazgo preliminar (D-12): el combustible pesa 25–55 % según la fracción del valor del tiempo; domina solo con fracción 0.3.

## 8.2 Relación con la literatura

> TODO: contrastar con Pramanik et al. (2020) (el promedio histórico es competitivo), Zafar & Ul Haq (2020), Mystakidis et al. (2025) y Ramírez Guzmán & Hernández Schaad (2019).

## 8.3 Contribución: exaptación [P22]

**[A3]** En términos del marco de Gregor y Hevner (2013), esta construcción corresponde a una exaptación: adapta soluciones conocidas de predicción de tráfico a un problema distinto, la estimación del costo del retraso para el trabajador, en un contexto con datos escasos.

> TODO: ampliar con lo aprendido.

## 8.4 Limitaciones [P18]

> TODO: con números concretos:
> - Periodo corto (N días hábiles) en noviembre, con vacaciones escolares y temporada de fin de año; observaciones por celda del promedio histórico.
> - Sin validación de campo: se mide concordancia entre fuentes, no exactitud.
> - Costo por tramo de corredor, no por viaje completo (D-08).
> - Una persona por vehículo [P15]; consumo en ralentí como aproximación conservadora.
> - Tiempo de viaje instantáneo (la API estima el tiempo al momento de la consulta, no el recorrido real).
> - Parámetros de costo de fuentes secundarias (ver anexo D).
