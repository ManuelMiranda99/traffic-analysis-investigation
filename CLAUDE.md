# Proyecto: retraso por congestión en la Ciudad de Guatemala

Proyecto de maestría (Investigación en Data Science). Un solo integrante trabaja en todas las fases. Responder en español.

## Al empezar y terminar

- Al inicio de una sesión (o si el usuario dice "sigamos donde lo dejamos"), usar la skill **`continuar`**.
- Al terminar (o si el usuario dice "cerremos"), usar la skill **`cerrar-sesion`**.
- Fuente de verdad del avance: `docs/ESTADO.md` → archivo de la fase actual en `docs/fases/` → `docs/decisiones.md`. Plan completo de referencia: `docs/plan_siguientes_pasos.md`.

## Reglas fijas

- **Google Cloud:** usar solo el proyecto `investigacion-ciencia-de-datos` (configuración de gcloud `investigacion`). Nunca `personal-projects`.
- **Recolección:** no cambiar la frecuencia (cada 10 min, lun-vie 05:00-20:50) ni regenerar `config/corridors.json`. Cualquier redespliegue se registra en `docs/decisiones.md`.
- **Llaves:** viven en Secret Manager (`google-maps-api-key`, `tomtom-api-key`, `mapbox-access-token`). Nunca imprimirlas ni escribirlas en archivos del repositorio. Para pedir una llave nueva, usar el canal seguro de secretos.
- **Cuota:** la Routes API tiene un tope de 1,100 solicitudes/día (el recolector usa 960). Las pruebas manuales con tráfico consumen de ese tope.
- **Fuentes:** Google = fuente principal de congestión; Mapbox = concordancia y variables adicionales (sin flujo libre); TomTom = solo flujo libre (sin tráfico en vivo en Guatemala); HERE descartado.
- **Metodología:** el estudio es descriptivo-predictivo; nada de lenguaje causal ("causa", "efecto de"). Costo reportado **por tramo de corredor**. Horizonte de 15 min por interpolación (D-07). Configuración de modelos congelada el 24-nov antes del fold 2. Resultados de Bogotá/METR-LA solo en el Anexo B.
- **Datos:** `data/` no se versiona; se descarga con `./scripts/sync_data.sh`. Contexto manual versionado en `context/`.

## Comandos útiles

- `uv run python scripts/status.py [YYYY-MM-DD]` — estado del recolector.
- `./scripts/sync_data.sh` — descargar datos y generar `data/processed/observations.parquet`.
- `uv run pytest -q` — pruebas.
- `uv sync --all-groups` — instalar dependencias (el grupo `analysis` tiene pandas, statsmodels, lightgbm, etc.).
