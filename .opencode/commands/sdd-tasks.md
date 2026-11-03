---
description: SDD · Divide el plan en tareas pequeñas y verificables (uso - /sdd-tasks 001-mvp)
agent: build
---

NO escribas código. Solo puedes crear specs/$1/tasks.md. Usa la skill sdd.

A partir de specs/$1/spec.md y specs/$1/plan.md genera specs/$1/tasks.md:
- Tareas pequeñas (20-30 minutos cada una), en orden de dependencia.
- Cada una con los RF/RNF que cubre y una línea Hecho cuando: verificable.
- Con checkboxes.
- Al final, una tabla de trazabilidad RF/RNF → tareas. Si algún RF o RNF queda sin tarea, avísame.
