# skills

Repositorio personal de skills de Alejo para desarrollar software con equipos de agentes de IA.

## Contenido

- [`alm-project-standard/`](alm-project-standard/SKILL.md) — metodología propia y portable para Hermes, Codex, OpenCode y Claude Code: estándar de proyectos, memoria Engram, orquestación de agentes, pruebas E2E, demos locales, Kanban, selección de modelos, observabilidad y aprendizaje supervisado. Orquesta versiones fijadas de las skills de Addy Osmani y Matt Pocock.

## Uso en Hermes

La skill está instalada en `~/.hermes/skills/software-development/alm-project-standard` mediante enlace simbólico a este repositorio. Para usarla en otro proyecto:

```bash
python3 -B ~/projects/skills/alm-project-standard/scripts/project.py RUTA --init CLAVE --stack go,typescript
python3 -B ~/projects/skills/alm-project-standard/scripts/packs.py RUTA install
```

Ver `alm-project-standard/SKILL.md` y sus referencias para el procedimiento completo.

## Pruebas

```bash
python3 -B -m unittest discover -s alm-project-standard/scripts -p 'test_*.py' -v
```

Las pruebas de `packs` y `watch` solo leen repositorios públicos de GitHub; las demás usan directorios temporales y red local.

## Gobierno y licencia

- Rama `main` protegida: PR obligatorio, CI obligatoria, sin force-push ni borrado.
- Los agentes implementan, prueban y abren PR; la fusión y el despliegue los autoriza el titular.
- Contenido privado; todos los derechos reservados al titular. Las licencias de dependencias originales se conservan en las copias instaladas por proyecto.
