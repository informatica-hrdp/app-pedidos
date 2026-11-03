---
description: SDD · Aplica un cambio de requisitos en orden spec, plan, tareas (uso - /sdd-change 001-mvp <cambio>)
agent: build
---

Cambio solicitado sobre la spec $1:
$ARGUMENTS

NO escribas código todavía. Usa la skill sdd.
1. Modifica primero specs/$1/spec.md y muéstrame el cambio. Espera mi aprobación.
2. Si el cambio contradice docs/decisiones-tecnicas.md, avísame y propón cómo resolverlo antes de seguir.
3. Con aprobación, actualiza plan.md.
4. Con aprobación, agrega o modifica tareas en tasks.md (no rehagas las ya terminadas) y actualiza la trazabilidad.
5. Registra el cambio en MEMORY.md.
Luego se implementa con /sdd-implement como siempre.
