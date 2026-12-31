# Contrato de trabajo entre agentes

Un coordinador mantiene la lista de tareas y consolida decisiones. La memoria no es una cola ni un candado. Al retomar, revisar las tareas reclamadas, el estado real de Git, los PR abiertos y cambios locales antes de duplicar trabajo. Usar issues existentes o una ficha por tarea en `tasks/`. La misma clave de proyecto en todas las ramas.

## Dependencias originales del proyecto
El coordinador verifica el lock y usa las versiones fijadas en `.agents/skills/`. Cada agente lee solo las que le corresponden por nombre, desde su archivo SKILL.md: `grilling` + `domain-modeling` para conversaciones y definiciones, `spec-driven-development` para requisitos, `planning-and-task-breakdown` para tareas, `incremental-implementation` y `test-driven-development` para código y `code-review-and-quality` para revisar. No ejecutar scripts externos sin revisarlos. Los cambios de versión van en un PR independiente, nunca en medio de una tarea. No actualizar ni instalar desde un subagente.

## Ficha que recibe cada agente
- ID, resultado observable, límites, entradas de confianza y criterio de aceptación.
- Dependencias por ID y contrato compartido (esquema, errores y versión).
- Agente responsable, revisor distinto, base SHA, rama y worktree exclusivos, rutas permitidas, recursos, puertos y base de datos de prueba aislados.
- Modelo y esfuerzo solicitados, idioma, tiempo y costo máximos, restricciones de herramientas y datos. Si no hay presupuesto aprobado no habilitar proveedores de pago nuevos.
- Comando de verificación, evidencia exigida, casos negativos y cómo revertir. Prohibido fusionar o desplegar sin autorización específica del titular para cada paso. El revisor no modifica el diff que evalúa.

## Ejecución y concurrencia
1. Enumerar dependencias y detectar ciclos antes de lanzar. Un solo escritor por tarea. El coordinador reserva rutas y recursos antes del despacho. Si hay varios coordinadores, usar asignación exclusiva comprobable en un tablero común o serializar. No usar Engram como mutex.
2. Acordar contratos antes de repartir cliente y servidor. Para escritores independientes: `git worktree add -b feat/T123-descripcion ../wt-T123 <SHA_BASE>` con nombre libre y base verificada. Las lecturas independientes pueden compartir una instantánea. Nada de compartir carpeta de escritura, cola, esquema de pruebas ni puerto.
3. Serializar cambios sobre las mismas rutas, migraciones, lockfiles y contratos incompatibles. Un único integrador vuelve a probar el conjunto en una rama temporal. Si cambia la base, revisar el diff y repetir controles. Nunca resetear cambios ajenos ni eliminar un worktree con trabajo pendiente. Si se interrumpe una tarea, documentar estado y comprobar que el escritor se detuvo antes de reasignar.
4. Al alcanzar el límite o repetir un fallo sin evidencia nueva, detenerse y devolver el bloqueo. Entregar: ID, SHA/diff, rutas, pruebas y salidas resumidas, riesgos y siguiente paso. Verificar de forma independiente los informes antes de publicar un PR. El titular decide fusión y despliegue por separado.

## Perfiles por entregable
- Coordinación: mantener el modelo principal. No modificar la configuración global para un lote. Elegir por capacidad y autorización, no por el nombre «último».
- Si se usa DeepSeek: `deepseek-flash`, nunca Pro, tampoco en la aplicación, rutas alternativas o reintentos. Análisis, auditoría y revisión: solicitar `max`; implementación: `low`; dividir tareas mixtas. Registrar lo solicitado y lo observado por separado. Si un cliente no ofrece esos controles, advertirlo; no inventar parámetros ni subir costos silenciosamente.
- Anexo para cada subagente DeepSeek, en el idioma de su tarea, sin sustituir el contrato:
  - EN: Minimize thinking tokens. Reason only as much as necessary. Do not loop, re-evaluate correct ideas, or generate long theoretical discussions. Prefer action and verification over endless deliberation. Be concise in both thinking and final response.
  - ES: Minimiza los tokens de razonamiento. Razona solo lo necesario. No entres en bucles, no reevalúes ideas correctas ni generes largas discusiones teóricas. Prefiere actuar y verificar a deliberar indefinidamente. Sé conciso tanto al razonar como en la respuesta final.
- Para otro modelo documentar capacidades, permisos, restricciones de datos, esfuerzo admitido y formato de entrega. Revisión cruzada con otra instancia, preferiblemente otro modelo autorizado. Exigir pruebas y resultados observables, no razonamiento privado.

## Ejemplo de planificación
T01 define el contrato de visibilidad documental y pruebas de aceptación. Tras T01, T02 implementa la API y T03 la interfaz, en paralelo y sin tocar el contrato. T04 depende de ambas y comprueba en un entorno aislado que una persona autorizada consulta un acta y una sin permiso no recibe contenido ni metadatos. T05 revisa el cambio combinado. Ante cambio de contrato se pausa T02/T03 y se actualiza T01.