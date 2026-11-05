---
name: cerrar-sesion
description: Registrar el avance al terminar una sesión de trabajo del proyecto de tráfico. Usar cuando el usuario diga "cerremos", "terminemos por hoy", "guarda el avance" o similar, o al completar una tarea grande.
---

# Cerrar la sesión y guardar el avance

1. **Marcar avances** en el archivo de la fase actual (`docs/fases/...`): cambia `- [ ]` por `- [x]` solo en tareas y entregables que realmente quedaron hechos y verificados (archivo existe, prueba pasa, notebook corre).
2. **Registrar decisiones** nuevas en `docs/decisiones.md` con el siguiente número `D-XX`, fecha, motivo y consecuencia.
3. **Actualizar `docs/ESTADO.md`:**
   - "Fase actual" y "Próximo paso concreto" (una acción específica y accionable).
   - Estado de cada fase en la tabla (⚪ 🟡 🟢 🔴). Si todas las tareas de una fase están hechas, márcala 🟢 y pasa la "Fase actual" a la siguiente.
   - Nueva entrada **arriba** en "Bitácora de sesiones" con la fecha de hoy: **Hecho**, **Sigue**, **Bloqueos**.
4. **Commit y push:** `git add -A` (verifica que no entren datos ni secretos: `data/`, `.env`), commit en español describiendo el avance, terminando con la línea de atribución que indique el sistema, y `git push`.
5. **Responder** con un resumen de 3–5 líneas: qué se hizo, qué sigue la próxima sesión y cualquier fecha clave cercana.
