# Retraso por congestión en la Ciudad de Guatemala

Proyecto del curso *Investigación en Data Science* (Maestría, 4.º trimestre 2026).
Integrantes: Angel Manuel Miranda Asturias, Rodolfo David Izaguirre Oliveros, Cristian Alexander Mazariegos Hernández.

**Pregunta:** ¿qué tan bien los datos de Google permiten predecir el retraso por congestión en días laborales, por
zona y horario, en la Ciudad de Guatemala, y cómo puede traducirse ese retraso en horas perdidas y costo por trabajador?

## Recolección

| Elemento | Valor |
|---|---|
| Fuentes | Google Routes API (`TRAFFIC_AWARE`) y TomTom Routing API (ver nota) |
| Corredores | 5 corredores × 2 sentidos = 10 rutas (`config/corridors.json`) |
| Frecuencia | Cada 10 min, lunes a viernes, 05:00–20:50 hora de Guatemala (96 franjas/día) |
| Infraestructura | Cloud Scheduler → Cloud Run Job `traffic-collector` → `gs://investigacion-ciencia-de-datos-traffic-raw/raw/` |
| Proyecto GCP | `investigacion-ciencia-de-datos` (región `us-central1`) |
| Llaves | Secret Manager: `google-maps-api-key`, `tomtom-api-key` (nunca en el repositorio) |
| Control de gasto | Cuota de Routes API: 1,100 solicitudes/día; Route Matrix: 0 |
| Alertas | Correo si el job registra cualquier error (`infra/alert_policy.json`) |

**Nota sobre TomTom:** TomTom no ofrece tráfico en tiempo real para Guatemala (solo cálculo de rutas), por lo que
sus tiempos son de flujo libre y su retraso es siempre 0. Ver la sección de decisiones pendientes en el informe.

### Corredores

| ID | Corredor | Entrada (km) | Salida (km) |
|---|---|---|---|
| `c1_roosevelt` | Calzada Roosevelt (Mixco – Trébol) | 5.8 | 6.4 |
| `c2_ces` | Carretera a El Salvador (Condado Concepción km 15.5 – Obelisco) | 13.3 | 13.1 |
| `c3_aguilar_batres` | Calzada Aguilar Batres (Puente Villa Lobos – Trébol) | 8.6 | 8.7 |
| `c4_petapa` | Avenida Petapa (Villa Hermosa – zona 12) | 10.7 | 10.2 |
| `c5_ca9_norte` | CA-9 Norte / Ruta al Atlántico (km 13 – Puente Belice) | 11.5 | 12.7 |

"Entrada" es hacia el centro y "salida" hacia la periferia. Cada ruta está fijada con 3 puntos intermedios con rumbo
para que Google no cambie de calle en hora pico. TomTom recibe la geometría completa como puntos de apoyo
(`supportingPoints`), así que ambas fuentes miden el mismo trayecto. Las semillas están en `config/corridor_seeds.yaml`
y la geometría se genera con `scripts/build_corridors.py`. **No regenerarla durante la recolección**, porque cambiaría
la definición de las rutas a mitad de la serie.

## Uso diario

```bash
uv sync --all-groups                      # instalar dependencias
uv run python scripts/status.py           # estado de hoy: franjas, éxito, último retraso
./scripts/sync_data.sh                    # descargar datos y generar data/processed/observations.parquet
uv run --group analysis jupyter lab       # análisis
```

## Operación (gcloud)

```bash
gcloud config configurations activate investigacion   # NO usar personal-projects
gcloud scheduler jobs pause  traffic-collector-every-10min --location=us-central1   # pausar
gcloud scheduler jobs resume traffic-collector-every-10min --location=us-central1   # reanudar
gcloud run jobs execute traffic-collector --region=us-central1 --wait                # ejecución manual
```

Redesplegar después de cambiar código:

```bash
gcloud run jobs deploy traffic-collector --source . --region=us-central1 \
  --service-account=traffic-collector@investigacion-ciencia-de-datos.iam.gserviceaccount.com \
  --set-secrets=GOOGLE_MAPS_API_KEY=google-maps-api-key:latest,TOMTOM_API_KEY=tomtom-api-key:latest \
  "--set-env-vars=^@^OUTPUT_BUCKET=investigacion-ciencia-de-datos-traffic-raw@PROVIDERS=google,tomtom" \
  --tasks=1 --max-retries=0 --task-timeout=300s --cpu=1 --memory=512Mi
```

## Estructura

```
config/            semillas y geometría de corredores
src/traffic_gt/    recolector (providers.py, collector.py, geo.py)
scripts/           construir corredores, estado, sincronizar y construir dataset
infra/             política de alertas
data/              (no versionado) raw/ y processed/
```
