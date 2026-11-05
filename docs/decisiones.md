# Registro de decisiones

> Cada decisión metodológica u operativa, con fecha y motivo. Sirve para la sección de métodos y limitaciones del informe.
> Formato: **D-XX (fecha) — decisión.** Motivo. Consecuencia.

**D-01 (2026-11-04) — Fuente principal: Google Routes API (`TRAFFIC_AWARE`).** Es la única con tráfico en vivo fuerte en Guatemala y es la fuente prometida en A2/A3. Costo estimado ~USD 125–160 en total.

**D-02 (2026-11-04) — 5 corredores × 2 sentidos (10 rutas), fijados con 3 puntos intermedios con rumbo.** Sin fijarlos, Google desviaba algunas salidas (CES por Muxbal; Petapa por Atanasio Tzul). La geometría (`config/corridors.json`) **no se regenera** durante la recolección.

**D-03 (2026-11-04) — Recolección cada 10 min, lun-vie 05:00-20:50 (96 franjas/día). No se modifica.** Decisión del equipo; recolectar cada 5 min duplicaría el costo y rompería la serie.

**D-04 (2026-11-04) — TomTom se conserva solo como flujo libre independiente.** No tiene tráfico en tiempo real en Guatemala (documentación oficial + prueba: retraso siempre 0). Sirve para contrastar el `static_duration_s` de Google.

**D-05 (2026-11-04) — HERE descartado.** Sin tráfico en Guatemala (duración = base = típica; Traffic Flow/Incidents v7 vacíos).

**D-06 (2026-11-04) — Mapbox `driving-traffic` incorporado desde 2026-11-04 20:50.** Tiene datos de congestión en Guatemala (40–97 % de segmentos con dato), pero ve menos congestión que Google y no expone flujo libre. Uso: concordancia entre fuentes y features adicionales (tiempo típico, congestión por segmento). Serie más corta que Google por un día.

**D-07 (2026-11-04) — Horizonte de 15 min por interpolación.** Como la serie es cada 10 min, se reportan horizontes nativos 10/20/30/60 min y el de 15 min se define como el promedio del retraso observado a +10 y +20 min (y la media de los pronósticos a 1 y 2 pasos para SARIMA). Se declara como desviación metodológica menor.

**D-08 (2026-11-04) — Costo "por tramo de corredor".** Los corredores miden 6–13 km y no se puede determinar el origen/destino real de las personas; el costo se reporta por tramo, no por viaje completo al trabajo.

**D-09 (2026-11-04) — Trabajo individual.** Manuel ejecuta todas las fases; se elimina el reparto por roles del plan maestro (sección 10).

**D-10 (2026-11-04) — Control de gasto.** Cuota diaria de Routes API = 1,100 solicitudes (Route Matrix = 0) y alerta por correo ante errores del recolector. Presupuesto con alertas en la cuenta de facturación del compañero: confirmado por Manuel (no verificable desde su usuario porque no tiene acceso a esa cuenta de facturación).
