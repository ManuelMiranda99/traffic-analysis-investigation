# Estado del proyecto

> Punto de entrada de cada sesión. Lo actualiza `/cerrar-sesion` al terminar.
> El plan completo está en [`plan_siguientes_pasos.md`](plan_siguientes_pasos.md) y las decisiones en [`decisiones.md`](decisiones.md).

**Fase actual:** F1 — Datos y EDA (F2 casi completa: falta solo la decisión formal de SARIMA el 16-nov)
**Próximo paso concreto:** vie 6-nov: `/eventos-atipicos` del 4 y 5-nov; luego F1 tarea 1, `src/traffic_gt/analysis/dataset.py` (malla de Guatemala con el esquema común y banderas de QC), que es lo único que falta para correr `run_backtest.py --dataset guatemala`.
**Fecha de entrega:** primeras dos semanas de diciembre 2026 (fecha exacta pendiente). Plan mínimo si es el 7-dic: ver [F6](fases/F6_redaccion_y_entrega.md).

## Avance por fase

| Fase | Archivo | Fechas | Estado |
|---|---|---|---|
| — | [Operación diaria del recolector](fases/00_operacion_diaria.md) | 4-nov → 4-dic | 🟢 En curso (recolectando) |
| F0 | [Arranque](fases/F0_arranque.md) | 5–8 nov | 🟢 Completa (5-nov) |
| F1 | [Datos y análisis exploratorio](fases/F1_datos_y_eda.md) | 9–13 nov | 🟡 Siguiente |
| F2 | [Pipeline de modelos con Bogotá](fases/F2_pipeline_modelos_bogota.md) | 9–18 nov | 🟢 Hecha el 5-nov (decisión SARIMA formal el 16-nov) |
| F3 | [Fold 1: evaluación formativa](fases/F3_fold1_formativo.md) | 21–24 nov | ⚪ Pendiente |
| F4 | [Corte y evaluación sumativa](fases/F4_corte_y_evaluacion_sumativa.md) | 27–29 nov | ⚪ Pendiente |
| F5 | [Costo, escenarios, fuentes y demostración](fases/F5_costo_escenarios_demo.md) | 30 nov – 2 dic | ⚪ Pendiente |
| F6 | [Redacción y entrega](fases/F6_redaccion_y_entrega.md) | 30 nov – 4 dic (buffer 11-dic) | ⚪ Pendiente |

Leyenda: ⚪ pendiente · 🟡 en curso · 🟢 completa / estable · 🔴 bloqueada

## Fechas que no se mueven

| Fecha | Hito |
|---|---|
| ~~dom 8-nov~~ | ~~Decisión sobre Bogotá~~ ✅ tomada el 4-nov (D-11) |
| vie 13-nov | Congelar definición del retraso y periodos pico/valle |
| lun 16-nov | Decisión SARIMA estacional vs. fallback Fourier |
| mar 24-nov | Congelar configuración de modelos (tag `config-frozen`) |
| vie 27-nov 20:50 | Corte de datos para el análisis |
| mié 2-dic | Borrador completo del informe |
| vie 4-dic 21:00 | Versión candidata; pausar Cloud Scheduler |

## Bitácora de sesiones

<!-- La más reciente arriba. Formato: fecha · qué se hizo · qué sigue · bloqueos -->

### 2026-11-05 (2.ª sesión)
- **Hecho:** F2 casi completa. `splits.py` (folds semanales y de Guatemala, horizonte de 15 min interpolado), `baseline.py` (HA, HA-franja, HA-pool, persistencia, naive estacional), `sarima.py` (SARIMA estacional + respaldo Fourier, pronóstico multi-origen exacto), `gbm.py` + `features.py` (LightGBM directo por horizonte, perfiles HA sin el propio día), `evaluate.py` (MAE/RMSE, skill, IC bootstrap por día), `scripts/run_backtest.py`, notebook 03 (curva de aprendizaje) y 16 pruebas. Bogotá y PEMS-BAY: SARIMA es el mejor; skill vs. HA a 15 min ≈ 0.55–0.65 (D-14).
- **Sigue:** eventos atípicos del 4 y 5-nov; F1 (`dataset.py`, contexto, EDA). Pendiente de decisión de Manuel (antes de F3): confirmar HA ruta × dow × hora como línea base oficial (HA-pool como referencia).
- **Bloqueos:** ninguno.

### 2026-11-05
- **Hecho:** F0 completa. Parámetros de costo con fuentes (D-12), usados como provisionales (D-13; verificación en F4). Esqueleto del informe en `reports/informe/` (caps. 1–4 con texto de A2/A3, referencias APA). Esquema común del panel (`analysis/panel.py`) y paneles de práctica de Bogotá (25,600 filas) y PEMS-BAY (120,960 filas). 6 pruebas pasando.
- **Sigue:** F1 `dataset.py` y F2 `splits.py`; eventos atípicos del 4 y 5-nov.
- **Bloqueos:** ninguno.

### 2026-11-04 (2.ª sesión)
- **Hecho:** evaluados los datasets de práctica con 2 agentes → Bogotá Bitcarrier cumple (10 rutas, 98.6 %) y PEMS-BAY como gemelo estructural de 10 min (D-11); skill `/eventos-atipicos` creada y probada (sin eventos el 4-nov; noticias del mismo día aún no indexadas); bitácoras `context/` y `docs/bitacora_recoleccion.md` creadas.
- **Sigue:** parámetros de costo (F0-4), esqueleto del informe (F0-5), scripts `prepare_*`; revisar eventos del 4 y 5-nov el viernes por la mañana.
- **Bloqueos:** ninguno.

### 2026-11-04
- **Hecho:** recolector desplegado (Cloud Run Job + Scheduler, cada 10 min, lun-vie 05:00-20:50) con Google, TomTom y Mapbox; 5 corredores × 2 sentidos fijados; cuota diaria de Routes API (1,100); alerta por correo; repositorio privado en GitHub. Probados Mapbox (incorporado) y HERE (descartado). Plan maestro generado y dividido en fases.
- **Sigue:** F0 — evaluar datos de Bogotá, crear bitácora de eventos atípicos, investigar parámetros de costo.
- **Bloqueos:** ninguno.
