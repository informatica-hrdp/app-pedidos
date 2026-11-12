# AGENTS.md

## Reglas fijas (no modificar)
- Lee MEMORY.md y docs/constitution.md antes de cualquier tarea.
- Sigue el flujo de la skill sdd. No pases de etapa sin aprobación explícita de una persona.
- La spec manda: si algo no está en la spec, no se implementa. Si falta una decisión, para y pregunta.
- Nunca uses datos reales de personas ni información sensible de la institución. Aplica la skill datos-sensibles.
- No leas ni escribas .env, credenciales ni claves.
- No hagas push, no despliegues y no toques bases de producción.
- No instales dependencias ni skills sin aprobación.
- Una tarea por vez. Tests primero. Detente al terminar.
- Responde en español.

## Proyecto (lo completa /init-sdd en la Etapa 5)
- Nombre y propósito: Pedidos de insumos por servicio. Los servicios cargan pedidos de insumos y Compras los recibe, consulta y exporta. Reemplaza una aplicación heredada en Visual FoxPro 6.
- Stack (detalle en docs/decisiones-tecnicas.md): Python + Django + MariaDB, con Docker Compose y servicios `web` y `db` separados, volumen persistente; despliegue en un servidor con Dokploy; respaldo diario desde el host con retención de 7 días.
- Comandos de arranque, tests, lint y checks de cierre:
  - Arranque local: `python manage.py runserver 0.0.0.0:8000`
  - Contenedor: `docker compose up -d --build`, `docker compose ps` y `docker compose down` (sin `-v`)
  - Tests: `python manage.py test`
  - Lint: `ruff check .`
  - Cierre de tarea: `python manage.py test`, `ruff check .`, `python manage.py makemigrations --check` y `check --deploy` con el perfil de producción (`DJANGO_DEBUG=0`, `PEDIDOS_HTTPS=1` y `DJANGO_SECRET_KEY` definida).
- Roles y autenticación, y categorías de datos (ver skill datos-sensibles): autenticación de Django con grupos Administrador, Compras y Servicio. Datos de categoría Personal (usuario, nombre y servicio) e Institucional (servicios, catálogo de insumos y precios de referencia). No se tratan datos de salud.
- Límites del agente (permitido sin preguntar / prohibido):
  - Permitido: crear y editar archivos del repositorio dentro de una tarea aprobada; ejecutar tests y lint; levantar y bajar contenedores Docker locales; consultar estado y diferencias de git.
  - Prohibido: `git push`, desplegar, tocar el servidor con Dokploy o cualquier base de producción; leer o escribir `.env` y credenciales; instalar dependencias o skills sin aprobación; ejecutar migraciones destructivas o borrar datos sin aprobación.
- Zona horaria y formato de fechas: America/Argentina/Buenos_Aires; fechas dd/mm/aaaa; horas en formato de 24 h.
- Skills instaladas: sdd, sdd-init, spec-lint, datos-sensibles, grill-me, systematic-debugging, django-security-review, django-migrations, django-testing.
