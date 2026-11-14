# Diccionario del dataset de modelado (D-19)

Archivo: `data/processed/dataset_modelo.parquet` · exportado como `data/export/dataset_modelo_guatemala_<ini>_a_<fin>.csv`.
Generado por `uv run --group analysis python -m traffic_gt.analysis.model_dataset` (lo corre `./scripts/sync_data.sh`).

**Unidad de observación:** una ruta (corredor × sentido) en una franja de 10 min de un día hábil.
**Llave:** `route_id` × `slot_local`. **Malla:** 10 rutas × 96 franjas (05:00–20:50) por día hábil desde el 4-nov-2026.
**Variable objetivo:** `delay_s` (D1, retraso por congestión de Google, en segundos). En el costo se usa `max(0, D1)`.

Tiempos en segundos; distancias en metros. Vacío = sin dato (ver `qc_missing_reason`).

## Identificación y tiempo

| Columna | Descripción |
|---|---|
| `dataset` | Siempre `guatemala`. |
| `route_id` | Ruta = corredor × sentido (p. ej. `c2_ces_entrada`). |
| `corridor_id` | Corredor (`c1_roosevelt`, `c2_ces`, `c3_aguilar_batres`, `c4_petapa`, `c5_ca9_norte`). |
| `direction` | `entrada` (hacia el centro) o `salida`. |
| `slot_local` | Inicio de la franja, hora de Guatemala. |
| `date` | Fecha. |
| `dow` | Día de la semana (0 = lunes … 4 = viernes). |
| `slot_idx` | Índice de franja en el día (0 = 05:00 … 95 = 20:50). |
| `hora` | Hora de la franja (`HH:MM`). |
| `freq_min` | Frecuencia de la malla (10). |
| `periodo` | Periodo del día (D-21): `pico_am` 06:00–10:59 · `valle` 11:00–15:59 · `pico_pm` 16:00–18:59 · `resto`. |

## Google (fuente principal)

| Columna | Descripción |
|---|---|
| `duration_s` | Tiempo de viaje con tráfico estimado por Google. |
| `static_duration_s` | Tiempo sin tráfico de Google (flujo libre; constante por ruta). |
| `distance_m` | Distancia de la ruta. |
| `delay_s` | **D1 = `duration_s − static_duration_s`** (objetivo). Puede ser negativo. |
| `tti` | Índice de tiempo de viaje = `duration_s / static_duration_s`. |
| `delay_tomtom_ff_s` | D3 = duración de Google − flujo libre de TomTom (análisis de sensibilidad). |
| `d3_valida` | D3 se usa solo si es verdadero (D-20: se excluyen Roosevelt salida y Aguilar Batres entrada). |
| `requested_at_utc` | Hora real de la consulta (UTC). |
| `qc_missing_reason` | Motivo del hueco: `antes_del_inicio`, `job_no_corrio`, `request_failed`; vacío si hay dato. |
| `qc_route_drift` | Distancia > 3 % distinta de la mediana de la ruta. |
| `qc_outlier` | Duración > 3 × flujo libre o > p99.5 de la ruta (solo señal de revisión, D-15). |
| `qc_late` | La consulta salió > 3 min después del inicio de la franja. |

## TomTom (solo flujo libre)

| Columna | Descripción |
|---|---|
| `tomtom_free_flow_s` | Tiempo sin tráfico de TomTom. |
| `tomtom_route_drift` | Desvío de ruta de TomTom (> 3 % de la mediana). |

## Mapbox (concordancia)

| Columna | Descripción |
|---|---|
| `mapbox_duration_s` | Tiempo de viaje con tráfico de Mapbox. |
| `mapbox_typical_s` | Tiempo típico de Mapbox para esa hora. |
| `mapbox_delay_typical_s` | `mapbox_duration_s − mapbox_typical_s`. |
| `mapbox_congestion_mean` | Congestión numérica media de los tramos con dato (escala 0–100 de Mapbox). |
| `mapbox_congestion_high_share` | Proporción de tramos con congestión ≥ 60 (alta o severa). |
| `mapbox_route_drift` | Desvío de ruta de Mapbox (> 3 % de la mediana). |

## Contexto

| Columna | Descripción |
|---|---|
| `dia_pago` | 1 si es día de pago (13-nov y 30-nov). |
| `black_friday` | 1 el 27-nov. |
| `feriado` | 1 si es feriado (ninguno en el periodo). |
| `vacaciones_escolares` | 1 en vacaciones escolares (todo el periodo). |
| `lluvia_mm` | Lluvia (mm) de la última hora completa ≤ franja en el corredor (Open-Meteo, D-16). |
| `evento_atipico` | 1 si la bitácora registra un evento en ese corredor, sentido y horario. |
| `evento_programado` | 1 si el evento es conocible de antemano (obra o evento masivo); única bandera de eventos que entra a LightGBM (D-18). |
| `evento_tipo` | Tipo(s) de evento separados por `;`. |
| `bitacora_revisada` | 1 si la bitácora de eventos de ese día ya fue revisada (si no, `evento_atipico = 0` no significa ausencia de eventos). |
