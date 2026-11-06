# 5. Diseño y desarrollo del artefacto

> Actividad de Peffers: **diseño y desarrollo**. Fases F2–F5.

## 5.1 Arquitectura

> TODO: diagrama de los dos componentes y su relación con el instrumento:
> instrumento (recolector) → panel de datos → **componente 1: predicción** (línea base, SARIMA, LightGBM) → **componente 2: método de costo** → salida (retraso, horas, Q) por ruta, hora de salida y escenario.

## 5.2 Componente 1: predicción del retraso

> TODO: implementación (`src/traffic_gt/analysis/`), features, configuración elegida en el fold 1 y congelada el 24-nov (tag `config-frozen`). Ciclos formativos: qué se cambió y por qué (F3).

## 5.3 Componente 2: método de costo

> TODO: implementación (`cost.py`), entradas y salidas, prueba con un caso calculado a mano.

## 5.4 Herramienta de demostración

> TODO: CLI `traffic-gt-costo` (ruta, hora de salida, día, modo, escenario) y notebook `08_demostracion.ipynb`.
