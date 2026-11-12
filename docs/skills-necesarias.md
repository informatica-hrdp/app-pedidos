# Skills necesarias — Etapa 3

Fecha: 2026-11-03; actualizado 2026-11-12.
Stack aprobado: Python + Django + MariaDB, con Docker Compose (`web` + `db`) y despliegue con Dokploy.
Mínimo exigido por el arranque: una skill de seguridad y una de testing.

| # | Área | Qué debe cubrir | Prioridad |
|---|------|-----------------|-----------|
| 1 | Seguridad en Django | Permisos por rol (Administrador, Compras, Servicio), protección CSRF, manejo de sesiones, secretos fuera del código, mensajes de error sin datos internos, control de acceso a archivos subidos y a exportaciones | Obligatoria |
| 2 | Testing en Django | TDD con `manage.py test`, datos ficticios reproducibles, pruebas de permisos por rol, de atomicidad del guardado, de duplicados a 48 h, de importación de catálogo y de exportaciones | Obligatoria |
| 3 | Base de datos y migraciones | Modelos Django, migraciones versionadas sobre MariaDB, importación masiva atómica del catálogo, respaldo diario y restauración, retención de 7 días | Alta |
| 4 | Despliegue con Docker y Dokploy | Compose con `web` y `db` separados, volumen persistente, healthchecks, política de reinicio, actualización sin pérdida de datos, respaldos desde el host | Alta |
| 5 | Interfaz y accesibilidad | Plantillas Django, diseño adaptable a computadora, tablet y celular, formularios usables, mensajes de validación claros | Media |
| 6 | Exportaciones Excel y PDF | Generación con `openpyxl` y `reportlab` respetando los modelos de `docs/formatos/`: cotización con campos vacíos y formato institucional FG-68 | Media |
| 7 | Datos sensibles | Ya instalada: `datos-sensibles`. Debe cubrir el uso de usuarios y servicios ficticios en pruebas y capturas | Obligatoria |

## Observaciones

- Etapa 4 cerrada el 2026-11-12: las skills de `biblioteca/skills/` (`django-migrations`, `django-security-review`) están instaladas y revisadas por el Responsable técnico y cubren las áreas 1 y 3.
- La skill de testing (`django-testing`) fue escrita para este proyecto, instalada y revisada; cubre el área 2.
- La skill de despliegue debe contemplar **Compose con `web` y `db` separados** y el respaldo diario desde el host.
