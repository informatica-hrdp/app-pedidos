---
description: SDD · Valida la spec requisito por requisito (uso - /sdd-validate 001-mvp)
agent: build
---

NO modifiques código. Recorre specs/$1/spec.md requisito por requisito (RF y RNF). Para cada uno indica qué test lo cubre y el resultado de ejecutarlo.

Los requisitos de interfaz que no se puedan testear automáticamente, verifícalos con el MCP de Chrome DevTools, incluida la vista móvil de 375 px.

Checks de cierre: los definidos en AGENTS.md, y una revisión de seguridad con las skills de seguridad instaladas: permisos en cada acción, secretos fuera del repositorio, modo depuración desactivado y ausencia de datos personales en logs, fixtures y archivos publicados.

Si algún requisito no está cubierto o falla, dilo claramente. NO arregles nada. Da un veredicto: ¿la spec está cumplida? Si no lo está, los arreglos entran por /sdd-change.
