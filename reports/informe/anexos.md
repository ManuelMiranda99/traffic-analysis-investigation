# Anexos

## Anexo A. Calidad de datos y bitácora

> TODO: completitud por día y ruta, franjas perdidas y su causa (`docs/bitacora_recoleccion.md`), eventos atípicos (`context/eventos_atipicos.csv`) y cruce con los 20 errores más grandes de cada modelo. [P16]

## Anexo B. Verificación del pipeline con datos externos

> **Único lugar del informe con resultados de Bogotá y PEMS-BAY** [P26].
> TODO: datasets (D-11): Bogotá Bitcarrier (oct-nov 2022, 15 min, 10 rutas) y PEMS-BAY (ene-jun 2017, reagregado a 10 min, 10 rutas); cómo se construyó el pseudo-retraso (`scripts/prepare_bogota.py`, `scripts/prepare_pems_bay.py`); tabla de métricas de los 3 modelos; tiempo de ajuste de SARIMA con periodo 96; curva de aprendizaje con 1, 2 y 3 semanas.

## Anexo C. Diagnósticos de SARIMA y comparación de errores

> TODO: Ljung-Box por ruta, parámetros, Diebold-Mariano o bootstrap como cuantificación de incertidumbre.

## Anexo D. Parámetros del costo y fuentes

> TODO: Tabla **T4** desde `config/cost_params.yaml` (valor, rango, fuente, fecha de consulta) y el estado de verificación de cada parámetro.

## Anexo E. Reproducibilidad

> TODO: repositorio, versiones, comandos (`uv sync --all-groups`, `./scripts/sync_data.sh`, `scripts/run_backtest.py`, `scripts/make_figures.py`), configuración congelada (`config-frozen`) y costo total de la recolección.
