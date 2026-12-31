# alm-project-standard · decisiones del proyecto

Tecnologías: Python 3 (solo herramientas de la skill) y Git. Stack: `python`.

## Propósito

Metodología propia y portable entre agentes de IA (Hermes, Codex, OpenCode, Claude Code) para iniciar, coordinar y entregar proyectos de software en cualquier lenguaje. Inspirada en Jan Polanco, Addy Osmani y Matt Pocock, con memoria compartida Engram y herramientas propias.

## Antes de implementar

- [x] Alcance acordado: crear la skill, publicarla como repo independiente y conservar instalación en Hermes.
- [x] Datos: sin secretos ni datos personales; catálogos de Osmani y Pocock fijados por commit y licencias conservadas.
- [x] Controles locales: `python3 -B -m unittest discover -s alm-project-standard/scripts -p 'test_*.py' -v`; paridad en CI (`.github/workflows/ci.yml`).

## Gobierno

- Rama estable `main`; PR obligatorio y CI obligatoria; sin force-push ni borrado.
- El titular autoriza por separado la fusión y el despliegue.
- Los agentes implementan, prueban y abren PR dentro del alcance encargado.
- La versión instalada en Hermes es un enlace simbólico a `alm-project-standard/`.

## Decisiones

| Fecha | Decisión | Motivo |
|---|---|---|
| 2026-12-30 | Crear repo `almeneses/skills` con la skill en `alm-project-standard/` | Proyecto independiente, versionado y distribuible desde GitHub |
| 2026-12-30 | Renombrar de `ai-project-standard` a `alm-project-standard` | Nombre propio en el repositorio de skills |
| 2026-12-30 | Dependencias Osmani/Pocock fijadas en `.ai-skills.lock.json` | Actualizaciones revisadas, no silenciosas |
| 2026-12-31 | DeepSeek siempre `deepseek-flash`, nunca Pro (agentes y apps) | Preferencia del titular |
