# Criterios de entrega

## Proyecto y CI
Para un repositorio nuevo confirmar stack, finalidad, visibilidad y licencia. El generador prepara el terreno, no sustituye los pasos siguientes. Revisar los archivos preservados; integrar a mano la clave, las instrucciones de memoria y exclusiones ausentes. No publicar .env, archivos de Engram, credenciales, sesiones ni trazas con PII. Crear README, bootstrap reproducible, convenciones de commits, plantillas de incidencias y señales de salud ajustadas al proyecto. Evitar plantillas sin contenido y no imponer herramientas Python a otros lenguajes.

| Componente | Comprobaciones de referencia, adaptar al proyecto |
|---|---|
| Python nuevo | uv con lock, Ruff lint y formato, pytest; respetar el stack de un repo anterior |
| Go | gofmt -l sin salida, go vet ./..., go test ./...; -race al probar concurrencia donde esté soportado |
| JS/TS | gestor del lockfile, instalación reproducible, lint, tipos, pruebas y build de scripts existentes |
| Rust | cargo fmt --check, cargo clippy, cargo test --locked cuando exista lockfile |
| Otro o mixto | seleccionar por manifiesto de cada componente; documentar comandos nativos; no inventar jobs |

Crear una interfaz común como `make check` y `make e2e` o equivalentes nativos reales. En monorepos recoger todas las salidas y fallar ante componentes sin comprobar. Configurar CI para cada PR con permisos mínimos, acciones revisadas y fijadas, sin desplegar, sin secretos de producción ni acceso a Engram. Ejecutar los mismos comandos localmente y en CI. Incluir un job agregado estable sin filtros que oculten fallos o saltos. No aceptar jobs vacíos o pruebas que siempre devuelven éxito.

## Qué probar primero
- Un E2E positivo y uno negativo por flujo crítico en entorno reproducible con datos sintéticos y limpieza. Web: navegador real, API y persistencia; probar móvil si corresponde. CLI: proceso real, salida, código y efectos. Servicios: contrato, BD y permisos. Primero reproducir el fallo; demostrar que la prueba lo detecta, luego corregir. Adjuntar evidencia mínima sin datos personales.
- Unitarias selectivas para dinero, redondeos, fechas, permisos, idempotencia, estados y concurrencia. En aplicaciones multiempresa validar que acciones no permitidas se rechazan en servidor, no solo que desaparece un botón. Probar transacciones simultáneas y reintentos sin efectos duplicados.
- IA: conjunto de casos sanitizados versionados y criterio observable por caso. En CI aislar proveedores externos con un adaptador determinista identificado. Evaluación real separada, con autorización, límites y reporte de modelo/versión, exactitud con soporte, abstenciones, latencia, costo y fallos de herramientas. No confiar al modelo permisos ni cálculos finales. Si el proveedor falla, no ejecutar acciones por defecto.

## Protección por defecto para un remoto nuevo autorizado
Verificar propietario y destino con `gh auth status` y `gh repo view OWNER/REPO --json nameWithOwner,visibility,defaultBranchRef,viewerPermission`. Antes de publicar código funcional, usar un arranque mínimo sin secretos para establecer main, si hace falta. Comprobar políticas de organización, reglas y protección clásica. Conservar reglas y excepciones legítimas más estrictas; ante fallo de acceso parar, no inferir ausencia. No habilitar auto-merge ni despliegues automáticos.

Usar un ruleset activo sin bypass para main. Preparar JSON en una carpeta temporal privada fuera del repo: `python3 <skill>/scripts/project.py . --policy > "$TMPDIR/regla.json"`. Sin argumentos de checks protege por PR, contra borrado y force-push, pero la CI aún queda pendiente. Crear una sola vez con `gh api --method POST "repos/$repo/rulesets" --input "$TMPDIR/regla.json"` únicamente tras confirmar que es un remoto nuevo autorizado sin regla equivalente. Conservar el ID devuelto y consultar `gh api "repos/$repo/rulesets/$id"` y `gh api --paginate "repos/$repo/rules/branches/main"`. Si falla, no publicar cambios de producto ni cambiar visibilidad para resolverlo.

Tras un PR de arranque, obtener nombres exactos de jobs obligatorios con `gh pr checks NUMERO --repo "$repo"`. Generar `--policy 'nombre real del control'` para revisar el delta. Añadir exigencia de controles y base actualizada únicamente a la regla propia, tras releerla y preservar configuración previa; no reemplazar reglas ajenas. Validar estado active, objetivo, actor sin bypass y checks reales por lectura. Sin confirmación informar protección parcial. Para desarrollador individual, cero aprobaciones técnicas obligatorias evita bloqueo por autoaprobación; **no equivale a autorización humana**, ni la garantiza GitHub. Si hay revisores elegibles y se acuerda, exigir al menos una aprobación independiente. No probar empujando directamente a main.

## Revisión final
Comprobar diff, licencias, datos, permisos, dependencias, cambios incompatibles y rollback. Documentar qué no se probó. Reproducir las pruebas sobre el último SHA. Abrir PR y verificar destino, URL y SHA. Parar. La autorización de fusión es específica al PR y revisión actual; cualquier cambio invalida la autorización previa. Un despliegue requiere otra autorización, con entorno y versión identificados. Verificar por separado fusión, despliegue y salud del servicio.