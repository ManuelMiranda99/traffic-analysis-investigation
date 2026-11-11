---
name: eventos-atipicos
description: Buscar y validar en noticias de Guatemala los eventos atípicos de tráfico (accidentes, cierres, manifestaciones, bloqueos, obras, eventos masivos, lluvias fuertes, fallas de semáforos) que afectaron a los 5 corredores del estudio en una fecha, y registrarlos en context/eventos_atipicos.csv. Usar cuando el usuario diga "eventos atípicos", "revisa las noticias de hoy/ayer", "bitácora de eventos" o como parte de la operación diaria.
---

# Eventos atípicos: búsqueda, validación y registro

Objetivo: alimentar la bitácora `context/eventos_atipicos.csv` (promesa P16 del estudio). Sirve para interpretar los errores grandes de los modelos. **Nunca inventar eventos**: cada fila necesita al menos una fuente con URL cuya fecha coincida.

## 1. Fechas a revisar

- Si el usuario da una fecha o rango, usar eso.
- Si no, revisar los **días hábiles** (lun-vie) desde el 2026-11-04 que **no** aparecen en `context/dias_revisados.csv`, del más antiguo al más reciente (máximo 3 días por corrida; si hay más pendientes, avisar).
- Solo importan eventos que ocurren entre **05:00 y 21:00** hora de Guatemala (ventana de recolección).
- **Retraso de indexación:** las notas del mismo día casi nunca aparecen en el buscador antes de la noche. Revisar un día **a partir de la mañana siguiente**. Si se revisa el mismo día, tratarlo como preliminar: no registrarlo en `dias_revisados.csv` (o registrarlo con `nota = preliminar, repetir`).

## 2. Corredores y palabras clave

| corridor_id | Corredor | Palabras clave / lugares |
|---|---|---|
| `c1_roosevelt` | Calzada Roosevelt (Mixco – Trébol) | Calzada Roosevelt, Mixco, Trébol, zona 7, zona 11, Montserrat, Pradera Mixco, Calzada San Juan, El Naranjo |
| `c2_ces` | Carretera a El Salvador (km 15.5 – Obelisco) | Carretera a El Salvador, CA-1 Oriente, Santa Catarina Pinula, Fraijanes, Condado Concepción, Puerta Parada, Muxbal, Bulevar Los Próceres, Obelisco, zona 10, zona 15, Vista Hermosa |
| `c3_aguilar_batres` | Calzada Aguilar Batres (Villa Lobos – Trébol) | Aguilar Batres, Villa Nueva, Villa Lobos, Bárcenas, zona 11, zona 12, Periférico, Trébol, Centra Sur, Metro Sur, CA-9 Sur |
| `c4_petapa` | Avenida Petapa (Villa Hermosa – zona 12) | Avenida Petapa, Calle Real de Petapa, San Miguel Petapa, Villa Hermosa, zona 12, zona 21, USAC, Atanasio Tzul |
| `c5_ca9_norte` | CA-9 Norte / Ruta al Atlántico (km 13 – Puente Belice) | Ruta al Atlántico, CA-9 Norte, zona 18, Puente Belice, Calle Martí, Lavarreda, Atlántida, El Chato, Chinautla, Palencia, San José Pinula (desvíos) |

Eventos de **toda la ciudad** (paro de transporte, manifestación masiva, apagón de semáforos generalizado, lluvia torrencial, evento masivo) se registran con `corridor_id = todos`.

## 3. Búsqueda (WebSearch, modo standard; varias búsquedas en paralelo)

Para cada fecha `D` (escribirla como "4 de noviembre de 2026" y también "4 nov 2026"):

1. Búsquedas generales:
   - `tránsito Ciudad de Guatemala D`
   - `accidente D Guatemala zona` · `manifestación bloqueo Guatemala D` · `cierre vial Guatemala D` · `PMT tránsito D` · `Provial D`
2. Búsquedas por corredor: `"<corredor>" D` (p. ej. `"Calzada Roosevelt" 4 de noviembre 2026`, `"Carretera a El Salvador" accidente noviembre 2026`).
3. Fuentes preferidas (usar `allowed_domains` cuando ayude): prensalibre.com, soy502.com, publinews.gt, lahora.gt, emisorasunidas.com, republica.gt, chapintv.com, guatevision.com, muniguate.com, mixco.gob.gt, provial.civ.gob.gt.
4. Páginas índice que conviene abrir directamente con WebFetch (listan notas con fecha):
   - https://www.prensalibre.com/tema/transito-en-ciudad-de-guatemala/
   - https://www.prensalibre.com/tema/transito-en-la-ciudad/
   - https://www.prensalibre.com/tema/manifestaciones/
   - https://www.prensalibre.com/tema/ruta-al-atlantico/
   (Las URL de Emisoras Unidas tienen la fecha en la ruta, `emisorasunidas.com/nacional/AAAA/MM/DD/...`, pero no existe página índice por día: usarlas para confirmar la fecha de una nota.)
5. Abrir con WebFetch las notas candidatas para confirmar **fecha, hora aproximada, lugar y sentido**. Descartar notas de otro día, de otra ciudad o sin lugar identificable.

### Eventos programados (próximos 7 días)

Buscar también lo que está **anunciado** para los próximos días hábiles, para anotarlo con anticipación: partidos en el Estadio Doroteo Guamuch Flores o en El Trébol (junto a C1/C3), conciertos, procesiones, desfiles, maratones, cierres por obras (p. ej. Aerometro, pasos a desnivel), paros o marchas anunciadas. Búsquedas: `cierres viales próxima semana Guatemala`, `PMT rutas alternas <fecha>`, `marcha anunciada Guatemala noviembre 2026`. Presentarlos aparte como "programados" (se registran cuando ocurren).

## 4. Validación y clasificación

Para cada evento candidato:

- **tipo:** `accidente` · `cierre_obra` · `manifestacion_bloqueo` · `evento_masivo` · `lluvia` · `semaforos` · `transporte_publico` · `otro`.
- **severidad:** `alta` (bloqueo total o carriles cerrados > 1 h en el corredor) · `media` (carril cerrado o reducción notable) · `baja` (incidente menor o cerca del corredor).
- **confianza:** `alta` (fuente oficial —PMT, Provial, municipalidad— o 2+ medios) · `media` (1 medio con lugar y hora) · `baja` (mención vaga). Proponer para registro solo `alta` y `media`; las `baja` se mencionan al usuario pero no se registran salvo que él lo pida.
- **hora_ini / hora_fin:** `HH:MM` aproximada; si la nota no da hora, dejar vacío y explicarlo en `nota`.
- **origen_hora:** de dónde sale la ventana horaria: `noticia` (hora publicada o deducida de la nota) · `usuario` (la aportó Manuel) · `datos` (deducida del retraso observado en el panel) · `sin_hora` (horas vacías). Preferir siempre una hora de la noticia; usar `datos` solo como último recurso y decirlo (D-18: esos eventos no se pueden comparar contra el mismo retraso).
- **sentido:** `entrada`, `salida`, `ambos` o vacío si no se sabe.

### Contraste con los datos (si existen)

Si hay datos del día (`uv run python scripts/status.py D` o `data/processed/observations.parquet`), comparar el retraso de Google en ese corredor y franja con el de otras franjas/días. Reportar si el evento **se ve** en los datos (p. ej. "retraso +25 min a las 07:30 vs. +8 min típico") o no. Esto es solo una observación; no cambia la confianza de la fuente.

## 5. Presentar al usuario ANTES de registrar

Mostrar en el chat una tabla por fecha:

| # | Hora | Corredor / sentido | Tipo | Severidad | Confianza | Qué pasó (1 línea) | Fuente |

Y debajo: eventos descartados (con motivo, en 1 línea cada uno) y, si aplica, "sin eventos relevantes para los corredores".

Preguntar: "¿Registro los eventos 1, 2, …? Puedes corregir o agregar eventos que conozcas." Si el usuario aporta un evento propio (lo vio en redes, lo vivió), registrarlo con `confianza = media` y `fuente_url = reportado por el usuario` salvo que dé un enlace.

## 6. Registrar

Tras la confirmación:

- Agregar filas a `context/eventos_atipicos.csv` (columnas: `fecha,hora_ini,hora_fin,origen_hora,corridor_id,sentido,tipo,severidad,confianza,descripcion,fuente_url,nota`). Fecha `YYYY-MM-DD`. Entrecomillar campos con comas. Un evento que afecta 2 corredores = 2 filas.
- Agregar una fila por fecha revisada a `context/dias_revisados.csv` (`fecha,revisado_el,n_eventos,nota`), incluso si hubo 0 eventos.
- Validar que el CSV sigue siendo legible: `uv run --group analysis python -c "import pandas as pd; print(pd.read_csv('context/eventos_atipicos.csv').tail())"`.
- No hacer commit por separado; queda para `/cerrar-sesion` (salvo que el usuario lo pida).
