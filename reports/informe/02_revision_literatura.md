# 2. Revisión de literatura y research gap

> Actividad de Peffers: **identificación del problema**. Fuente: A2 (versión literaria preliminar y research gap) y A3 (research gap final).
> TODO: revisar redacción, agregar la tabla de 9 referencias de A2 como anexo o tabla resumida, y verificar la indexación de Carvajal Castillo & Argueta Mayorga (2025).

## 2.1 Conceptos centrales

**[A2]** Congestión vehicular; costos de tiempo de traslado; infraestructura para la gestión del tránsito; datos de tránsito; predicción del tránsito.

## 2.2 Estado del conocimiento

### La congestión como costo económico y social

**[A2]** La literatura regional coincide en que la congestión urbana es un problema económico, con costos directos asociados al tiempo y costos indirectos sobre el funcionamiento de las ciudades (Calatayud et al., 2021). Esos costos indirectos se han cuantificado con datos masivos: en diez áreas metropolitanas latinoamericanas, una reducción del 10 % en el retraso vehicular se asocia con una disminución del 3.4 % en los accidentes (Sánchez González et al., 2021). El efecto también alcanza el bienestar: en once ciudades de la región, el retraso atribuible a la congestión, y no el tiempo de viaje sin tráfico, se asoció con mayor probabilidad de síntomas depresivos (Wang et al., 2019). Ninguno de estos estudios incluye Guatemala. La evidencia local disponible es descriptiva: en una encuesta a 450 trabajadores con vehículo propio, el traslado promedio fue de 79 minutos frente a 21 minutos estimados sin tráfico, y la respuesta más frecuente sobre gasto en transporte fue el 20 % del salario (Ramírez Guzmán & Hernández Schaad, 2019). Por su muestreo no probabilístico y sus datos autorreportados, estas cifras indican la dirección del problema, pero no permiten estimar su magnitud.

### La medición del tráfico con fuentes de bajo costo

**[A2]** En el área metropolitana de Guatemala, el tiempo de viaje y la congestión explican los flujos de movilidad mejor que la distancia en kilómetros, y los modelos regionales ajustan mejor que un modelo general (Carvajal Castillo & Argueta Mayorga, 2025). Esto sugiere que la ciudad debe analizarse por zonas o corredores y no como una unidad homogénea. Ante la falta de sensores, estudios en Ecuador, Bangladesh y Pakistán han usado datos de Google como alternativa escalable y de bajo costo (García-Ramírez, 2020; Pramanik et al., 2020; Zafar & Ul Haq, 2020). Sin embargo, la exactitud de esa fuente no está resuelta: García-Ramírez (2020) tuvo que calibrar los indicadores de color de Google contra mediciones de campo y advierte que su precisión en países en desarrollo es desconocida. Además, la evidencia proviene de periodos y áreas limitadas, como un mes de datos en una sola zona de Dhaka (Pramanik et al., 2020).

### La predicción de la congestión

**[A2]** Las revisiones recientes coinciden en que los modelos de aprendizaje automático y profundo capturan mejor que los estadísticos las condiciones complejas y cambiantes del tráfico (Yin et al., 2022; Mystakidis et al., 2025). Esa ventaja se ha demostrado sobre todo con conjuntos de datos de ciudades con alta cobertura de sensores, y un modelo entrenado en una ciudad puede no funcionar en otra (Mystakidis et al., 2025). Con datos de Google, un Random Forest alcanzó 92 % de precisión al clasificar el estado de la congestión en Islamabad (Zafar & Ul Haq, 2020), y modelos simples lograron anticipar la congestión a corto plazo en Dhaka (Pramanik et al., 2020). Ambos estudios coinciden en un punto relevante para este proyecto: el tráfico de los días laborales es más difícil de predecir que el de los fines de semana. Ninguno traduce sus predicciones en horas perdidas o en costo para quien se traslada, conexión que Mystakidis et al. (2025) identifican como prácticamente ausente en la literatura.

> TODO (opcional): un párrafo sobre la valoración del tiempo de viaje (Waters, 1996; US DOT, 2016) que sustenta el método de costo.

## 2.3 Limitaciones de la evidencia y research gap

**[A2]** Limitaciones encontradas:

- **Guatemala está fuera de la evidencia regional.** Los estudios de costo y de bienestar no incluyen la ciudad, y la evidencia local de costo es una encuesta descriptiva a conductores con muestreo no probabilístico.
- **La exactitud de Google no está validada localmente.** Las fuentes de bajo costo son escalables, pero su precisión en ciudades en desarrollo es incierta y requiere calibración con datos de campo (García-Ramírez, 2020).
- **La evidencia de predicción es corta y estrecha.** Los estudios con Google cubren pocas zonas y periodos breves, y coinciden en que los días laborales son los más difíciles de predecir (Pramanik et al., 2020; Zafar & Ul Haq, 2020).
- **Predicción y costo están desconectados.** Los estudios de predicción evalúan exactitud, pero no traducen el retraso pronosticado en horas perdidas ni en costo para el trabajador (Mystakidis et al., 2025).

**[A3] Research gap final.** La literatura muestra que los datos de Google permiten medir y predecir la congestión a bajo costo en ciudades sin sensores, y que el retraso por congestión tiene costos económicos y de bienestar para quienes se trasladan. Sin embargo, todavía existe evidencia limitada sobre la exactitud de esos datos en la Ciudad de Guatemala, sobre qué tan bien predicen el retraso en días laborales por zona y horario, y sobre cómo convertir ese retraso pronosticado en horas y costo por trabajador. Esto es relevante porque, sin esa conexión, las predicciones no informan decisiones concretas, como escalonar horarios de entrada, y porque las estimaciones de costo que existen para el país dependen de autorreportes. Nuestro proyecto podría contribuir mediante la construcción de una serie de tiempos de viaje por corredores de la ciudad con datos de Google, la comparación de modelos de predicción en días laborales con validación cronológica y la traducción del retraso predicho en horas perdidas y costo estimado por trabajador.
