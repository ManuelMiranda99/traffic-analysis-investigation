# Operación diaria del recolector (transversal: 4-nov → 4-dic)

**Qué es:** mantener viva la recolección y registrar el contexto del día. Son ~10 minutos al final de cada día hábil.
**Por qué importa:** cada franja perdida no se recupera, y los eventos atípicos explican los errores grandes de los modelos (promesa P16).

## Rutina diaria (días hábiles, después de las 21:00)

- [ ] `uv run python scripts/status.py` → esperar **96 franjas** y 100 % de consultas ok (Google, TomTom, Mapbox).
- [ ] Si llegó un correo de alerta: `gcloud logging read 'resource.labels.job_name="traffic-collector" AND severity>=ERROR' --limit=20 --project=investigacion-ciencia-de-datos`.
- [ ] Revisar noticias de tráfico del día (PMT Guatemala, PMT Mixco, Provial, Emixtra, Prensa Libre, Soy502) y anotar en `context/eventos_atipicos.csv` cualquier cierre, accidente grave, manifestación o evento que afecte a un corredor.
- [ ] Si se perdieron franjas, anotar fecha, horas y causa en `docs/bitacora_recoleccion.md`.

## Rutina semanal (viernes)

- [ ] `./scripts/sync_data.sh` para descargar datos y regenerar `data/processed/observations.parquet`.
- [ ] Revisar en la consola de Google Cloud → Facturación el gasto acumulado (esperado: ~USD 30/semana después de agotar las 5,000 gratuitas del mes).
- [ ] Revisar el panel de uso de Mapbox (esperado < 100,000 solicitudes/mes).

## Fechas especiales

| Fecha | Qué hacer |
|---|---|
| vie 13-nov y lun 30-nov | Días de pago (quincena): anotarlos como contexto |
| vie 27-nov | Black Friday **y** día de corte: anotarlo; después de las 20:50 se hace el corte (F4) |
| vie 4-dic 21:00 | Pausar: `gcloud scheduler jobs pause traffic-collector-every-10min --location=us-central1 --project=investigacion-ciencia-de-datos` |

## Reglas

- **No** regenerar `config/corridors.json` ni cambiar la frecuencia (D-02, D-03).
- Si hay que redesplegar el recolector, usar el comando del README y anotar el cambio en `docs/decisiones.md`.
