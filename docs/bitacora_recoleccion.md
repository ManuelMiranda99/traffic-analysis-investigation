# Bitácora de recolección

> Franjas perdidas, fallos, redespliegues y cualquier anomalía del instrumento de recolección.
> Formato: fecha · franjas afectadas · proveedor · causa · acción.

- **2026-11-04** · Inicio de la recolección a las 18:50 (13 franjas: 18:50–20:50). Primer día parcial; el primer día completo es el 5-nov.
- **2026-11-04** · Mapbox agregado desde la franja de 20:50 (redespliegue). Antes de esa hora solo hay Google y TomTom.
- **2026-12-11** · Fin de la recolección: `traffic-collector-every-10min` pausado después de la franja de 20:50 (96/96). La pausa prevista para el 4-dic no se había aplicado. Sin franjas perdidas por la pausa.
- **2026-12-11** · Desmontaje: datos crudos descargados y verificados (2,605 objetos, sumas de verificación iguales). Borrados el job de Scheduler, el job de Cloud Run, la alerta y su canal, el repositorio de Artifact Registry, el bucket de código fuente y los 3 secretos. Se conserva `gs://investigacion-ciencia-de-datos-traffic-raw`.
- **2026-12-11** · Borrada también la llave de API `traffic-collector` (recuperable durante 30 días).
