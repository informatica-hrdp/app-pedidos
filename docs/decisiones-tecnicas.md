# Decisiones técnicas — Etapa 3

Fecha de inicio: 2026-11-03
Estado: cerrado para la spec 001-mvp (2026-11-06); actualizado el 2026-11-13 por el endurecimiento del acceso.
Regla: cada decisión se registra con su justificación y la alternativa descartada. Nada se decide sin confirmación del Responsable técnico.

## Contexto

Sistema de pedidos de insumos por servicio. Reemplaza una aplicación heredada en Visual FoxPro 6. La spec vigente es `specs/001-mvp/spec.md`.

Existe una aplicación en funcionamiento con estas características observadas en el repositorio:
- Servidor: Python con Flask (`app.py`), plantillas Jinja y Tailwind por CDN.
- Base de datos: MySQL, acceso con `mysql-connector-python` (`db.py`), credenciales por `.env`.
- Exportaciones: `pandas` + `openpyxl` para Excel y `reportlab` para PDF.
- Sin pruebas automatizadas, sin lint ni integración continua.
- Hallazgos de seguridad abiertos: clave de sesión escrita en el código, endpoint de importación de catálogo sin autenticación, ausencia de CSRF y errores internos expuestos al usuario.

## Restricciones declaradas

- El sistema debe ejecutarse con **Docker en un servidor interno**; la base MariaDB va en un contenedor separado del servicio web (declarado el 2026-11-03, actualizado el 2026-11-12).
- Acceso solo desde la **red interna**.
- Disponibilidad **24 horas**, todos los días.
- Volumen: ~15 servicios, más de 7 pedidos por día.
- Usuarios y servicios se administran desde el **panel de administración** de Django, restringido al rol Administrador (decisión del 2026-11-03).
- El intercambio con otros sistemas es por **Excel y PDF**; no hay integración automática.

## Categorías de datos

- **Personal:** usuario, nombre del usuario y servicio asignado. No se prevé DNI, CUIL, legajo ni datos de salud.
- **Institucional:** servicios, catálogo de insumos y precios de referencia.
- **Salud:** no aplica; el sistema no trata datos de pacientes.
- **Base (siempre):** ningún dato real en pruebas, fixtures ni capturas.

## Decisiones

| Tema | Decisión | Justificación | Alternativa descartada | Estado |
|------|----------|---------------|------------------------|--------|
| Stack | Python + Django + MariaDB | El Responsable técnico mantiene el sistema y considera que Django administra mejor los permisos y roles | Seguir con Flask + MySQL (código existente, menor riesgo inicial, pero permisos y estructura más artesanales) | Aprobado 2026-11-03 |
| Alcance del cambio | Se reescribe la capa de servidor; se reutilizan pantallas, reglas de negocio y datos | Evita rehacer producto y conserva el conocimiento del dominio | Empezar de cero en todo | Aprobado 2026-11-03 |
| Datos iniciales | Arranque limpio, sin migrar historial; los pedidos nuevos empiezan en la puesta en marcha | El Solicitante decidió no migrar; el historial viejo queda en la base actual y FoxPro | Migrar pedidos históricos desde MySQL | Aprobado 2026-11-03 |
| Base de datos en desarrollo | SQLite local para desarrollo y pruebas; MariaDB en el servicio `db` de Compose | No hay MariaDB en la máquina de desarrollo y usar la base heredada es peligroso: Django intentó conectarse a la base del hospital al leer el `.env` viejo | Usar la base MySQL heredada (descartado por riesgo de tocar producción) | Aprobado 2026-11-06 (T22), actualizado 2026-11-12 |
| HTTPS | El despliegue interno definido el 2026-11-12 usa HTTP sin TLS, solo en red interna/VPN y sin exposición a Internet, con `PEDIDOS_HTTPS=0`. El perfil `PEDIDOS_HTTPS=1` queda disponible si se habilita TLS | El Responsable técnico priorizó la simplicidad operativa en una red interna; el riesgo de credenciales y cookies sin cifrar queda aceptado y registrado | Dejar HTTP también en producción (antes descartado por cookies sin `Secure`; ahora aceptado solo en red interna/VPN) | Aprobado 2026-11-04 (perfil TLS), actualizado 2026-11-12 (sin TLS) |
| Despliegue | Docker Compose con dos servicios: `web` (Django + Gunicorn) y `db` (imagen oficial de MariaDB con volumen persistente); se desarrolla en la máquina del Responsable técnico y se despliega en un servidor interno con Dokploy | Actualización 2026-11-12: separa la base para aislar recursos, actualizar la aplicación sin tocar los datos y respaldar desde el host | Contenedor único con MariaDB embebida (aprobado 2026-11-03, descartado por acoplamiento y respaldo dentro del contenedor) | Aprobado 2026-11-12 |
| Respaldo | Volcado diario desde el host con `mariadb-dump` contra el servicio `db`, a una carpeta del servidor, retención de 7 días; Dokploy administra la copia externa de los `.sql.gz` verificados | Pedido del Solicitante; el respaldo local no depende de que el contenedor web esté sano y usa la imagen oficial de la base; la copia externa protege ante la pérdida del servidor | Respaldo con `cron` dentro del contenedor (descartado: mezcla credenciales y operación con la aplicación), respaldo semanal o copiar el volumen en caliente (descartado: copia inconsistente) | Aprobado 2026-11-12, actualizado 2026-11-13 |
| Autenticación y roles | Autenticación local de Django y grupos Administrador, Compras y Servicio; altas y cambios por el panel de administración | Aprovecha lo que trae el stack, evita SQL manual y deja registro de cambios; el Solicitante descartó el SSO y la integración con Active Directory el 2026-11-12 | Carga directa por SQL, sin panel; SSO con proveedor externo (descartado por decisión del Solicitante) | Aprobado 2026-11-03, actualizado 2026-11-12 |
| Duración de sesión | 8 horas absolutas desde el inicio, con middleware que cierra aunque la cookie siga vigente | Evita sesiones abiertas todo el día en equipos compartidos | Solo `SESSION_COOKIE_AGE` (la cookie puede renovarse al guardar la sesión) | Aprobado 2026-11-13 (T36) |
| IP auditada | IP de origen desde `X-Forwarded-For` solo cuando `PEDIDOS_CONFIAR_PROXY=1`; si no, `REMOTE_ADDR` | Permite auditar a la persona detrás del proxy interno de Dokploy sin confiar en cabeceras de clientes directos | Confiar siempre en el encabezado (permite falsificar la IP) | Aprobado 2026-11-13 (T35) |
| Límite de intentos | 10 fallos por IP en 15 minutos, bloqueo de 15 minutos en `IngresarView`; un ingreso exitoso reinicia el conteo | El proxy no distingue fallos de ingresos exitosos; la auditoría sí, y no agrega dependencias | Rate limit por solicitudes en el proxy (cuenta ingresos exitosos y no distingue fallos) | Aprobado 2026-11-13 (T37) |
| Pruebas | `python manage.py test` | Es el runner incluido en Django; no agrega dependencias | pytest-django (dependencia adicional) | Aprobado 2026-11-03 |
| Lint | Ruff | Una sola herramienta rápida y con configuración mínima | flake8 o ningún linter | Aprobado 2026-11-03 |
| Zona horaria y formatos | America/Argentina/Buenos_Aires; fechas dd/mm/aaaa; horas de 24 h | Coincide con la spec (RNF-11) y con el uso real | UTC en pantalla | Aprobado 2026-11-03 |
| Límites del agente | Puede crear y editar archivos de una tarea aprobada, correr pruebas y lint, y levantar Docker local. Prohibido: push, despliegue, base de producción, `.env`, instalar dependencias sin aprobación y migraciones destructivas | Reglas fijas de `AGENTS.md` y decisión del Solicitante | Agente con permisos amplios | Aprobado 2026-11-03 |
| Excel de cotización | MOTIVO = observación general del pedido; DEPÓSITO = servicio; se agrega el campo SOLICITA (vacío queda en blanco); proveedor y precios quedan vacíos | El modelo `37161.xls` tiene MOTIVO y DEPÓSITO, que el sistema no guarda, y la spec pide número, fecha, necesidad y depósito; el criterio de T16 pide que "Solicita" vacío quede en blanco | Dejar MOTIVO y DEPÓSITO vacíos o no incluir SOLICITA | Aprobado 2026-11-05 |
| PDF FG-68 | Origen = servicio; Solicitante = "Solicita" (vacío en blanco); logo institucional en `static/images/logo.png`; se agregan hora del pedido, fecha/hora de impresión y "Pág. X de Y" | El modelo `33001.PDF` usa "Origen" para el servicio y RF-32 pide logo, solicitante, hora y numeración de páginas | Dejar Origen vacío o no incluir el logo | Aprobado 2026-11-05 |
| Interfaz y CSS | Tailwind CSS 3.4.19 compilado con npm a `static/css/app.css` y versionado; sin CDN; paleta derivada del logo institucional (#008AB9). Node solo se usa en desarrollo (`npm ci && npm run css:build`); producción sirve el CSS estático | El plan exige Tailwind compilado y versionado; la red interna no debe depender de un CDN y producción no necesita Node | Tailwind por CDN (dependencia externa y sin compilación) o CSS escrito a mano (se aparta del plan) | Aprobado 2026-11-05 |
| Operación del contenedor | El servicio `db` usa la imagen oficial de MariaDB con healthcheck y volumen; el servicio `web` usa un `entrypoint.sh` que espera la base, aplica migraciones y ejecuta Gunicorn como el usuario sin privilegios `pedidos`. La imagen web no incluye MariaDB ni `cron` | Actualización 2026-11-12: cada proceso tiene una responsabilidad y la base se puede actualizar o respaldar sin reconstruir la aplicación | Contenedor único con MariaDB y `cron` embebidos (aprobado 2026-11-06, descartado por acoplamiento) | Aprobado 2026-11-12 |
| Red y puertos | `db` solo existe en la red interna de Compose y no publica puertos; `web` publica 8000 o queda detrás del proxy de Dokploy | Evita exponer la base a la red y deja un único punto de entrada | Publicar 3306 en el host (descartado por seguridad) | Aprobado 2026-11-12 |
| Contenido del respaldo | Solo la base de datos | La aplicación no persiste archivos subidos: el Excel del SIDICO se procesa en memoria y los estáticos viajan en la imagen | Respaldar también archivos subidos (no existen) | Aprobado 2026-11-06 (T22) |
| Logs y errores | Registro en la consola del contenedor con un filtro que elimina la query string y las trazas; plantilla `500.html` genérica; auditoría en base de accesos e importaciones | RNF-03 y RNF-09; evita exponer datos personales y detalles internos | Registrar trazas completas (riesgo de datos personales) | Aprobado 2026-11-06 (T23) |
| Límite del archivo de catálogo | 20 MB | El archivo real del SIDICO supera los 5 MB; 20 MB cubre el caso sin aumentar de forma desmedida el uso de memoria | 5 MB (rechaza el archivo actual) o 50 MB (más memoria) | Aprobado 2026-11-06 (T25) |
| Encabezado del PDF FG-68 | Logo institucional; leyenda "Sistema de Gestión de Compras" en 12 pt en la esquina superior derecha, sin leyenda debajo del logo; sin el bloque "Sistema de Gestión de Calidad" ni su código, revisión y fecha; sin el nombre de la institución | Actualización del 2026-12-17 del Solicitante: trasladar la leyenda al lugar del bloque de calidad con letras medianas y quitar ese bloque | Duplicar la leyenda en ambos lugares o conservar el bloque de calidad (descartado por pedido del Solicitante) | Aprobado 2026-11-06 (T26), actualizado 2026-12-17 |
| Apertura del PDF al guardar | Envío con `fetch` y pestaña reservada dentro del clic; si el guardado es exitoso, el PDF se abre en la ventana nueva y la pestaña original recarga el formulario vacío con el aviso "Pedido guardado". Si hay validación, error o duplicado sin confirmar, no se abre la ventana y se conservan los datos. Sin JavaScript se mantiene la redirección al PDF | Pedido del Solicitante del 2026-11-10 para imprimir o descargar sin perder el formulario y poder cargar otro pedido enseguida | `target="_blank"` en el formulario (el error se mostraría en la ventana nueva y la original quedaría con datos viejos) o pantalla intermedia con enlaces (más pasos) | Aprobado 2026-11-10 (T29) |

## Puntos abiertos

1. **Listado de usuarios:** el Solicitante no lo tiene disponible ahora. Al poner en marcha se cargarán a mano o desde un listado que consiga más adelante.
2. **Carga inicial del catálogo:** se hace importando el Excel del SIDICO, como en la operación normal.
3. **Contenido del respaldo:** resuelto en T22: solo la base de datos, porque la aplicación no persiste archivos subidos.
4. **SSO compartido:** resuelto el 2026-11-12. El Solicitante decidió no usar un proveedor de identidad ni integrarse con Active Directory; se mantiene la autenticación local de Django con los roles y el servicio en la base de Pedidos.
5. **Copia de respaldos fuera del servidor:** resuelta el 2026-11-13. El host mantiene el respaldo local diario con retención de 7 días y Dokploy administra la copia externa a partir de los `.sql.gz` verificados. Falta configurarla y probar la restauración desde esa copia en el servidor antes del cierre del despliegue.
