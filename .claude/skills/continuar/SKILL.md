---
name: continuar
description: Retomar el proyecto de tráfico donde se quedó. Usar al inicio de cada sesión de trabajo o cuando el usuario diga "sigamos donde lo dejamos", "continuemos", "¿en qué vamos?" o similar.
---

# Retomar el proyecto

Sigue estos pasos en orden y luego responde en español.

1. **Leer el estado.** Lee `docs/ESTADO.md` completo (fase actual, próximo paso, última entrada de la bitácora de sesiones).
2. **Leer la fase actual.** Abre el archivo de `docs/fases/` que corresponde a la fase actual. Identifica las tareas y entregables sin marcar (`- [ ]`).
3. **Revisar el recolector** (si hoy o ayer fue día hábil). Ejecuta `uv run python scripts/status.py` (y con la fecha del último día hábil si hoy es fin de semana o antes de las 05:00). Si hay menos de 96 franjas en un día hábil completo o consultas fallidas, avísalo primero y propone revisar los logs:
   `gcloud logging read 'resource.labels.job_name="traffic-collector" AND severity>=ERROR' --limit=20 --project=investigacion-ciencia-de-datos`.
4. **Revisar el calendario.** Compara la fecha de hoy con la tabla "Fechas que no se mueven" de `docs/ESTADO.md` y con las fechas de la fase. Si una fecha clave está a 2 días o menos, o ya pasó sin cumplirse, dilo explícitamente.
5. **Revisar git.** `git status --short` y `git log --oneline -5`, por si quedó trabajo sin commit.
6. **Responder con un resumen corto:**
   - Dónde vamos (fase, % de tareas de la fase completadas).
   - Estado del recolector (franjas de ayer/hoy).
   - Alertas de fechas.
   - **Propuesta concreta para esta sesión** (1–3 tareas de la fase actual, empezando por el "Próximo paso" de ESTADO.md), y pregunta si arrancamos con eso.

No empieces a modificar código ni datos hasta que el usuario confirme la propuesta o pida otra cosa.

Reglas del proyecto que siempre aplican (ver `CLAUDE.md` y `docs/decisiones.md`): no cambiar la frecuencia de recolección ni regenerar `config/corridors.json`; usar solo el proyecto `investigacion-ciencia-de-datos`; resultados de Bogotá solo en el Anexo B.
