# F0 — Arranque (jue 5 – dom 8 nov)

**Objetivo:** dejar listo todo lo que no depende de tener muchos datos de Guatemala: los datos de Bogotá para practicar, las bitácoras y los parámetros económicos del costo.
**Depende de:** nada (la recolección ya corre).
**Plan maestro:** secciones 2 (F0), 3.3, 5 y 6.

## Tareas

1. [x] Probar Mapbox y HERE → Mapbox incorporado, HERE descartado (D-05, D-06).
2. [x] **Evaluar datos de Bogotá** — cumple (D-11). Bitcarrier oct–nov 2022 + PEMS-BAY como gemelo estructural. Falta pasar la lógica a `scripts/prepare_bogota.py` y `scripts/prepare_pems_bay.py` (scripts de evaluación en `scripts/external_eval/`).
   - Fuente: datos abiertos de Bogotá, Secretaría Distrital de Movilidad, "Velocidad Actual en Vía" (y alternativas del catálogo).
   - **Criterio de aceptación:** ≥ 4 semanas continuas de días hábiles, resolución ≤ 15 min, ≥ 10 tramos, longitud del tramo disponible.
   - Si no cumple → **METR-LA** (a más tardar el 10-nov). Si METR-LA también falla → datos sintéticos (solo para pruebas).
   - Registrar la decisión en `docs/decisiones.md`.
3. [x] **Crear bitácoras versionadas:** (+ skill `/eventos-atipicos` y `context/dias_revisados.csv`)
   - `context/eventos_atipicos.csv` con columnas `fecha,hora_ini,hora_fin,corridor_id,tipo,fuente_url,nota`.
   - `docs/bitacora_recoleccion.md` (franjas perdidas y su causa).
4. [x] **Investigar parámetros de costo** y llenar `config/cost_params.yaml` (valor, rango, fuente, fecha de consulta):
   - Salario mínimo 2026, actividades no agrícolas, departamento de Guatemala, + bonificación incentivo (MINTRAB).
   - Ingreso laboral promedio urbano metropolitano (INE, ENEI más reciente).
   - Precio del galón de gasolina súper/regular (MEM, precios de referencia semanales).
   - Consumo en ralentí o congestión (galones/hora) para un vehículo de 1.5–2.0 L, con fuente.
   - Fracciones del valor del tiempo (0.3 / 0.5 / 1.0) con referencias de guías de evaluación de proyectos.
5. [x] **Esqueleto del informe** en `reports/informe/` con las secciones de Peffers (plan, sección 8.3), copiando el marco de A2/A3. → `reports/informe/` (un archivo por capítulo; caps. 1–4 con el texto de A2/A3).

## Entregables

- [x] `scripts/prepare_bogota.py` → `data/external/bogota/panel.parquet` y `scripts/prepare_pems_bay.py` → `data/external/pems_bay/panel.parquet`, ambos con el esquema de Guatemala Esquema común en `src/traffic_gt/analysis/panel.py` (D-13). Bogotá: 25,600 filas (40 días × 64 franjas × 10 rutas, 98.6 % completo). PEMS-BAY: 120,960 filas (126 días × 96 × 10, sin huecos).
- [x] Decisión sobre Bogotá registrada en `docs/decisiones.md` (D-11).
- [x] `context/eventos_atipicos.csv` y `docs/bitacora_recoleccion.md` creados.
- [x] `config/cost_params.yaml` con al menos el 50 % de los parámetros con fuente (100 %; 3 marcados como `pendiente` de verificar en fuente primaria).
- [x] `reports/informe/` con la estructura de secciones.

## Criterio de "hecho"

Recolección estable (≥ 95 % de franjas desde el 5-nov), datos de práctica listos y decisión de Bogotá tomada el domingo 8-nov.
