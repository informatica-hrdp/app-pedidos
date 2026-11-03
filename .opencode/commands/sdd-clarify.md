---
description: SDD · Detecta y resuelve ambigüedades de una spec (uso - /sdd-clarify 001-mvp)
agent: build
---

NO escribas código. Solo puedes modificar specs/$1/spec.md y MEMORY.md. Usa las skills sdd y spec-lint.

Aplica spec-lint sobre specs/$1/spec.md y busca además: requisitos ambiguos o no verificables, contradicciones, RNF faltantes, casos límite sin cubrir y Preguntas abiertas.
Pregúntame DE UNA EN UNA hasta resolverlos. Después actualiza la spec, vacía de Preguntas abiertas lo resuelto y detente a esperar mi aprobación.
