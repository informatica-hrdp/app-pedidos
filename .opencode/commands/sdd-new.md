---
description: SDD · Inicia una nueva spec en un proyecto ya armado, solo requisitos (uso - /sdd-new <idea>)
agent: build
---

NO escribas código. Solo puedes crear archivos dentro de specs/ y docs/, y actualizar MEMORY.md. Usa las skills sdd y spec-lint.

Si MEMORY.md no indica Etapa: 6, detente y explica que primero hay que terminar /init-sdd.

Idea de la nueva funcionalidad:
$ARGUMENTS

1. Lee docs/constitution.md, AGENTS.md y las specs existentes para no duplicar ni contradecir requisitos.
2. Haz la entrevista de requisitos sin tecnología, preguntas DE UNA EN UNA (los temas de las Etapas 0 y 1 de sdd-init). Guarda las respuestas en docs/notas-NNN.md.
3. Crea specs/NNN-nombre/spec.md con la plantilla de la skill sdd (NNN = siguiente número libre).
4. Si algún requisito exige cambiar el stack o una decisión de docs/decisiones-tecnicas.md, avísame antes de seguir.
5. Detente a esperar mi aprobación. Después sigue /sdd-clarify.
