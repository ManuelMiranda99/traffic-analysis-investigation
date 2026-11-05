# F5 — Costo, escenarios, fuentes y demostración (lun 30 nov – mié 2 dic)

**Objetivo:** traducir el retraso predicho a horas y quetzales, analizar la sensibilidad, comparar fuentes y construir la demostración del artefacto.
**Depende de:** F4 (predicciones finales) y F3 (`cost.py` v1).
**Plan maestro:** secciones 6, 7 y 8.5; promesas P2, P3, P12–P15, P19, P21, P25.

## Tareas

1. [ ] **Costo final** por tramo de corredor (D-08), por viaje, día (entrada + salida) y mes (21 días hábiles; sensibilidad 20–22):
   - Horas perdidas `H = max(0, D̂)/60`.
   - Costo de tiempo `H × φ × w / ocupación` con ocupación = 1.
   - Combustible extra `H × consumo_ralentí × precio_galón` (método A; método B por curva de velocidad es opcional).
   - Proporción tiempo / total (responde "qué domina el costo").
2. [ ] **Matriz de escenarios 2 × 3:** salario mínimo vs. ingreso promedio ENEI × φ = 0.3 / 0.5 / 1.0 (tabla T8).
3. [ ] **Tornado** de un factor a la vez (F9) y umbral de precio de combustible en el que el combustible igualaría al tiempo.
4. [ ] **Escenarios de hora de salida** (hipotéticos, no efectos): curva costo vs. hora de salida cada 10 min (F11) y Δ de salir ±30 min. Dos modos: "planifico el día anterior" (HA/SARIMA) y "decido 30–60 min antes" (LightGBM).
5. [ ] **Comparación de fuentes** (`notebooks/07_fuentes_comparacion.ipynb`):
   - Flujo libre Google vs. TomTom (dispersión, razón, Bland-Altman) → F5.
   - Google vs. Mapbox: correlación de Spearman del retraso por franja, coincidencia de la hora pico, acuerdo en "congestionado" → T9.
   - % de franjas con retraso 0 en TomTom (evidencia de falta de tráfico en vivo).
   - Plausibilidad frente a Ramírez Guzmán (2019). Redactar como **concordancia**, no exactitud.
6. [ ] **Demostración:** `notebooks/08_demostracion.ipynb` (2 corredores contrastantes, trabajador típico) y CLI `traffic-gt-costo --ruta ... --salida 07:00 --dow lunes --modo planificado|corto-plazo`.

## Entregables

- [ ] `analysis/cost.py` final, `notebooks/06_costo_sensibilidad.ipynb`.
- [ ] Tabla **T8** y figuras **F9**, **F10** (costo apilado tiempo vs. combustible), **F11**.
- [ ] Notebook 07, figura **F5** y tabla **T9**.
- [ ] Notebook 08 y CLI `traffic-gt-costo` (corre en < 1 min desde un repositorio limpio).

## Criterio de "hecho"

Fórmula escrita y probada, al menos 6 escenarios del valor del tiempo, tornado con 6 o más parámetros y demostración funcionando de punta a punta.
