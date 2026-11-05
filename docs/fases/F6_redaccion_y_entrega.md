# F6 — Redacción y entrega (lun 30 nov – vie 4 dic; buffer hasta el 11-dic)

**Objetivo:** escribir el informe final con la estructura de Design Science Research (Peffers et al., 2007), preparar la presentación y cerrar la recolección.
**Depende de:** F4 y F5. La metodología se adelanta desde F3.
**Plan maestro:** secciones 8.2–8.4 y 9; promesas P18, P21–P23, P26.

## Estructura del informe (`reports/informe/`)

1. Introducción: identificación del problema y motivación (A2).
2. Revisión de literatura y research gap (A2/A3).
3. Objetivos de la solución.
4. Metodología: enfoque, alcance, diseño observacional y longitudinal, DSR, FEDS, **instrumento de recolección (no es parte del artefacto)**, datos y calidad, variable de retraso, modelos, validación, método de costo.
5. Diseño y desarrollo del artefacto.
6. Demostración.
7. Evaluación: resultados predictivos, sensibilidad, comparación de fuentes.
8. Discusión: las tres respuestas de conocimiento (predecibilidad, degradación por horizonte, qué domina el costo), exaptación (Gregor & Hevner, 2013) y limitaciones.
9. Conclusiones.

Anexos: A, calidad y bitácora; B, verificación del pipeline con Bogotá; C, diagnósticos SARIMA y Diebold-Mariano; D, parámetros y fuentes de costo; E, reproducibilidad.

## Tareas

1. [ ] Borrador completo con todas las figuras y tablas (**mié 2-dic**).
2. [ ] Limitaciones con números: días observados, obs. por celda de HA, periodo de vacaciones y fin de año, sin validación de campo, costo por tramo, 1 persona por vehículo, tiempo de viaje "instantáneo", Mapbox con serie más corta.
3. [ ] Revisión de lenguaje: cero usos de "causa" o "efecto de"; usar "se asocia con" y "predice".
4. [ ] Versión candidata (**vie 4-dic**) y presentación (**sáb 5-dic**).
5. [ ] **Pausar Cloud Scheduler el vie 4-dic a las 21:00.**
6. [ ] Opcional: holdout extra con la semana del 30-nov al 4-dic usando la configuración congelada.

## Entregables

- [ ] Informe final (`reports/informe/`).
- [ ] Presentación (`reports/presentacion/`).
- [ ] Repositorio limpio y reproducible (README con instrucciones del análisis).
- [ ] Recolector pausado.

## Plan mínimo si la entrega es el lunes 7-dic

- **Imprescindible:** panel hasta el 27-nov; HA, LightGBM y SARIMA (o su fallback); folds 1 y 2; tablas T5–T7; costo con matriz 2 × 3, tornado y escenario ±30 min en 2 corredores; comparación de fuentes; notebook de demostración; informe y presentación.
- **Se elimina:** holdout de la semana 5, Diebold-Mariano, Monte Carlo, método B de combustible, CLI pulida (basta el notebook), análisis extenso de lluvia.
- **Fechas fijas:** configuración congelada 24-nov, resultados 29-nov, borrador 2-dic, versión final 5-dic.
