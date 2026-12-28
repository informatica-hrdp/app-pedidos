# MEMORY

Plantilla: 1.0
Etapa: 6
Proyecto: Pedidos de insumos por servicio (reemplazo de aplicación heredada en Visual FoxPro 6)

## Etapas
0 Base · 1 Requisitos · 2 Clarificación · 3 Entrevista técnica · 4 Búsqueda de skills · 5 Arnés completo · 6 Listo

## Estado
Actualizado: 2026-12-28.
- Spec vigente: `specs/001-mvp/` con `spec.md`, `plan.md` y `tasks.md` completos.
- Implementación: T1 a T38 cerradas; Etapa 1 (base separada con Compose) completa; T35 agrega la IP de origen detrás del proxy interno, T36 la sesión absoluta de 8 horas, T37 el bloqueo de 10 fallos por IP y T38 la documentación y verificación. La Etapa 1 (T30–T33) se commitea el 2026-11-12; T34 agrega solo el registro de la verificación. El SSO y Active Directory quedaron descartados el 2026-11-12.
- Imagen Docker: `pedidos-web` construida el 2026-11-12 sin MariaDB ni `cron`; Compose levanta `db` (MariaDB 11.8) y `web`, aplica migraciones y responde `/login` en local. Reinicio en frío y reinicio de `web` verificados; el volumen `pedidos_datos_mariadb` conserva los datos.
- Respaldo: `scripts/respaldo-host.sh` genera `respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz`, comprime, verifica y aplica retención de 7 días. Dokploy administra la copia externa de esos archivos verificados. Restauración probada en una base descartable con datos ficticios (T32 y T34); falta probar la restauración desde la copia externa en el servidor.
- Verificación integral T34: login real, búsqueda de insumos, alta de pedidos, PDF, Excel, duplicado 409, permisos por servicio, admin, auditoría, reinicio de `web`, `down`/`up` sin `-v` y restauración de 2 pedidos ficticios. Sin datos reales.
- Documentación y versión: README, `.env.example`, puesta en marcha, despliegue, respaldo, changelog y `VERSION` actualizados a `1.5` para el endurecimiento del acceso (T38) y la copia externa de respaldos. Constitución y `AGENTS.md` actualizados con aprobación del Responsable técnico.
- Seguridad: revisión pre-despliegue del 2026-11-12 sin fallas de código; TLS decidido sin habilitar (HTTP solo en red interna/VPN, riesgo aceptado); sesión de 8 horas, IP de origen detrás del proxy interno y bloqueo de 10 fallos por IP implementados y documentados (RNF-13 a RNF-15). La copia externa de respaldos la administra Dokploy y debe configurarse y verificarse en el servidor.
- Skills: 9 instaladas en `.agents/skills/` y revisadas en la Etapa 4.
- Recuperación de clave por correo (enmienda aprobada 2026-12-11): T39 a T42 completadas. Flujo de restablecimiento con vistas built-in de Django (enlace de 1 hora, mensaje genérico), email obligatorio en admin de usuarios, SMTP configurable por variables de entorno (clave como secreto; proveedor y remitente actualizados el 2026-12-16, ver sección 13 del plan). Tests y checks en verde.
- Enmienda del 2026-12-14 (precio de referencia fuera de rango en el SIDICO): T43 completada y verificada; rechazo con fila y código, catálogo anterior intacto, sin migración. Suite en verde (336 pruebas), Ruff sin hallazgos, `makemigrations --check` sin cambios y `check --deploy` sin advertencias con perfil de producción.
- Enmienda del 2026-12-16 (remitente y proveedor SMTP para recuperación de clave): spec (RNF-17 y CA-33) y plan (sección 13) aprobados por el Solicitante en conversación. Sin cambios en el flujo de enlace de un solo uso. Tareas T44–T46 aprobadas; T44 cerrada en rojo (14 tests, 2 fallos esperados) y T45 cerrada en verde (14 tests del módulo OK); settings, Compose, `.env.example`, README y guías usan Gmail y el marcador; sin direcciones antiguas en archivos versionados. T46 cerrada: 338 tests OK, Ruff sin hallazgos, `makemigrations --check` sin cambios y `check --deploy` sin avisos con perfil de producción y clave larga descartable. Revisión de seguridad de la enmienda: configuración y secretos por entorno, sin dependencias nuevas ni cambios en vistas/SQL/plantillas/logs. Falta la comprobación de envío real por parte del Responsable técnico con la cuenta Gmail ya configurada, y decidir commit/merge/push. Tests ejecutados en contenedor con SQLite aislada (`py -3` del host no tiene Django instalado).
- Próximo paso: commit/merge/push según decida la persona responsable (el agente no hace push). Sigue pendiente el despliegue en Dokploy y la copia externa de respaldos.
- Enmienda del 2026-12-17 (encabezado del PDF FG-68): T47 a T49 completadas y verificadas. La leyenda "Sistema de Gestión de Compras" va en 12 pt a la derecha y se eliminó el bloque de calidad/FG-68/revisión/fecha; aplica a todos los PDF. Suite 340/340 con el marcador SMTP inyectado por entorno, Ruff sin hallazgos, `makemigrations --check` sin cambios y `check --deploy` sin avisos con perfil de producción. Versionado 1.6. No se copió la dirección real del remitente a ningún archivo.
- Enmienda del 2026-12-28 (enlace «Manual de uso» y manual con capturas reales): T50 a T52 completadas. El pie derecho de `templates/base.html` pasa de «Pedidos de insumos» a «Manual de uso», enlazado a `/static/manual/manual-usuario-pedidos.pdf` (también en el menú móvil). `docs/manual-usuario-pedidos.docx` (7 capturas reales de la app con logo del hospital y datos ficticios), `static/manual/manual-usuario-pedidos.pdf` (8 páginas) y copia `docs/manual-usuario-pedidos.pdf`. Capturas tomadas en el entorno descartable `pedidos-manual` (puerto 8001, volumen `manual_datos_mariadb`), nunca de `pedidos-mudanza` ni de producción. Suite 342/342 con SQLite aislada y marcador SMTP inyectado, Ruff sin hallazgos, `makemigrations --check` sin cambios y `check --deploy` sin avisos con perfil de producción. Los cambios siguen sin commitear ni pushear: el commit requiere aprobación y el push/redespliegue en Dokploy los hace el Responsable técnico. Sigue pendiente crear el primer usuario Administrador en Dokploy (`createsuperuser` + grupo Administrador) y verificar la copia externa de respaldos.
- Mudanza a la computadora nueva: el repositorio está en `D:\PYTHON\APP HOSPITAL\Pedidos`; Git y su integridad se verificaron. Python host es 3.15.2 (no se necesita para el flujo Compose); Docker Desktop 29.9.3 y Compose 5.5.1 responden. Al iniciar el proyecto Compose predeterminado se encontró un volumen existente, cuyas credenciales no coinciden con las nuevas del `.env`; se detuvieron esos contenedores sin borrar el volumen. La aplicación está corriendo y saludable en el proyecto aislado `pedidos-mudanza`, con un volumen nuevo `pedidos-mudanza_datos_mariadb`; usar `docker compose -p pedidos-mudanza ...` para administrarlo. `/login` respondió HTTP 200; Ruff pasó; las 316 pruebas pasaron usando SQLite aislada; `makemigrations --check` no detectó cambios. Tras regenerar la persona usuaria `DJANGO_SECRET_KEY` localmente y recrear solo `web`, `check --deploy` pasó sin advertencias. No se leyó ni modificó `.env`, no se restauró ni importó ninguna base, y el contenido de los volúmenes preexistentes sigue sin inspeccionar.
- Verificación funcional en la compu nueva (2026-11-18): Docker Desktop se reinició y los contenedores `pedidos-mudanza` volvieron a estar healthy. `/login` respondió 200 y el recorrido completo con datos ficticios, dentro de una transacción revertida, pasó 17/17: alta de pedido con insumo, PDF FG-68 `inline`, Excel de pedido y de consulta, permisos por servicio y de Compras, y acceso del rol Administrador al panel. La única comprobación que se ajustó fue la de "mismo PDF": la spec exige la misma URL del pedido, no bytes idénticos, porque el FG-68 lleva una línea "Impreso" con hora actual. Se generó y validó `respaldos/pedidos-2026-11-18_115606.sql.gz` con `scripts/respaldo-host.sh` apuntando al proyecto aislado. Checks de cierre en contenedor: 316 pruebas OK, Ruff sin hallazgos, `makemigrations --check` sin cambios y `check --deploy` sin advertencias. No se importaron ni borraron datos y los conteos de la base aislada quedaron iguales.

## Aprobaciones
2026-11-03 · Etapa 1 (requisitos) · aprobada por el Solicitante del proyecto en conversación
2026-11-03 · Etapa 2 (clarificación) · aprobada por el Solicitante del proyecto en conversación
2026-11-03 · Etapa 3 (entrevista técnica) · aprobada por el Responsable técnico en conversación
2026-11-12 · Etapa 4 (búsqueda de skills) · aprobada por el Responsable técnico en conversación
2026-11-03 · Etapa 5 (arnés completo) · aprobada por el Responsable técnico en conversación
2026-11-12 · Etapa 6 (listo) · aprobada por el Responsable técnico en conversación
2026-11-12 · Cambio de arquitectura de 001-mvp (Etapa 1: base separada con Compose) · spec, decisiones técnicas, plan y tareas aprobados por el Responsable técnico en conversación
2026-11-12 · Actualización de `docs/constitution.md` y `AGENTS.md` para Compose (servicios `web` y `db`, respaldo desde el host) · aprobada por el Responsable técnico en conversación
2026-11-12 · Cancelación del SSO y de la integración con Active Directory (segunda etapa de arquitectura) · aprobada por el Responsable técnico en conversación
2026-11-12 · Despliegue sin TLS en red interna/VPN, sin exposición a Internet · aprobada por el Responsable técnico en conversación
2026-11-13 · Endurecimiento del acceso (RNF-13 a RNF-15): sesión de 8 h, IP de origen detrás del proxy interno y bloqueo de 10 fallos por IP · spec, plan y tareas aprobados por el Responsable técnico en conversación
2026-11-13 · Respaldo: el host mantiene el respaldo local diario y Dokploy administra la copia externa de los `.sql.gz` verificados · aprobada por el Responsable técnico en conversación
2026-11-17 · Mudanza de la computadora de desarrollo: continuar con Docker Compose/MariaDB; aplazar la decisión sobre datos iniciales · aprobada por el Solicitante en conversación
2026-11-17 · Mudanza de la computadora de desarrollo: conservar el volumen MariaDB existente y usar proyecto Compose aislado para validar la aplicación; no importar datos · aprobada por el Solicitante al continuar la mudanza
2026-11-17 · Mudanza de la computadora de desarrollo: regeneración local de `DJANGO_SECRET_KEY`; `check --deploy` validado · confirmada por el Solicitante en conversación
2026-12-11 · Enmienda 001-mvp (recuperación de clave por correo, email obligatorio en usuarios) · spec aprobada por el Solicitante en conversación
2026-12-14 · Enmienda 001-mvp (precio de referencia fuera de rango en importación del SIDICO: rechazo con fila y código) · spec aprobada por el Solicitante en conversación
2026-12-16 · Enmienda 001-mvp (remitente y proveedor SMTP configurables en el entorno, Gmail `smtp.gmail.com:587` con contraseña de aplicación; dirección real solo en el entorno) · spec aprobada por el Solicitante en conversación
2026-12-17 · Enmienda 001-mvp (encabezado del PDF: sin bloque de calidad y leyenda de Compras de 12 pt en la esquina superior derecha, en todos los PDF) · spec, plan y tareas aprobados por el Solicitante en conversación
2026-12-28 · Enmienda 001-mvp (pie «Manual de uso» con enlace al PDF y manual Word/PDF con capturas reales de la app y datos ficticios) · solicitada por el Solicitante en conversación; spec, plan y tareas registradas

## Decisiones
- El pedido pertenece al **servicio**, no a la persona; la gente rota de servicio y el historial se conserva.
- El pedido **no tiene estado** en esta versión (se retiró del alcance el 2026-11-03).
- Duplicado = mismo servicio + mismos insumos y cantidades dentro de 48 h; el sistema **avisa** y la persona decide.
- Obligatorios: servicio (automático), necesidad y al menos un insumo con cantidad > 0. "Solicita" y "Observación" opcionales.
- Catálogo SIDICO: solo Compras; reemplaza todo el catálogo en forma atómica; archivo inválido no toca el catálogo vigente.
- Los pedidos guardados no se editan ni se eliminan.
- Alta de pedidos: textos "Agregar insumo" y "Buscar insumo"; búsqueda por descripción o código. PDF FG-68 sin nombre de institución y con "Sistema de Gestión de Compras" debajo del logo. Aprobado 2026-11-06 (T26).
- No se registra qué persona cargó el pedido: identificación por servicio, fecha y hora.
- Detalle en `docs/notas-requisitos.md` y `specs/001-mvp/spec.md`.
- Necesidad: se mantienen los seis valores actuales.
- Catálogo: importación manual por una persona de Compras, sin periodicidad fija.
- Exportaciones: Excel con modelo de cotización (proveedor y precios vacíos) y PDF con formato institucional FG-68; las pueden usar todos los usuarios; "Solicita" vacío sale en blanco.
- Auditoría: se registran accesos e importaciones; el pedido se identifica por servicio, fecha y hora.
- Servicio del usuario: uno solo, tomado de su registro; los cambios se hacen desde el panel de administración (rol Administrador).
- Disponibilidad: 24 horas, todos los días.
- Restricción declarada y resuelta en la Etapa 3, actualizada el 2026-11-12: el sistema corre con Docker en un servidor interno; la base MariaDB va en un contenedor separado del servicio web.
- Stack aprobado: Python + Django + MariaDB; Docker Compose con `web` y `db` separados, volumen persistente, despliegue con Dokploy; respaldo diario desde el host con retención de 7 días; pruebas con `manage.py test` y lint con Ruff; zona America/Argentina/Buenos_Aires. Detalle en `docs/decisiones-tecnicas.md`.
- Interfaz: Tailwind CSS 3.4.19 compilado con npm y versionado en `static/css/app.css`; sin CDN. Node solo se usa en desarrollo. Aprobado 2026-11-05.
- Alta de pedidos: buscador con debounce de 300 ms, modal de cantidad con Escape/Enter, tabla en escritorio y tarjetas en móvil; validaciones junto al campo y aviso de duplicado con confirmación.
- Consulta y detalle: filtros con "Limpiar", tabla en escritorio y tarjetas en móvil/tablet, conteo de resultados, botones de exportación visibles y cantidades sin ceros. Aprobado 2026-11-06.
- Contenedor y respaldo: MariaDB en el servicio `db` con imagen oficial y volumen; Gunicorn en el servicio `web`; respaldo diario desde el host a las 03:00 con retención de 7 días; solo se respalda la base. Dokploy administra la copia externa de los `.sql.gz` verificados, no el volumen en caliente. Aprobado 2026-11-06 (T22), actualizado 2026-11-12 (Etapa 1) y 2026-11-13 (copia externa).
- SSO y Active Directory (segunda etapa de arquitectura): descartados el 2026-11-12. Se mantiene la autenticación local de Django; Pedidos conserva roles y servicio en su base y solo entran personas autorizadas previamente. Sin MFA.
- Logs y errores: salida a consola con filtro que quita la query string y las trazas; plantilla `500.html` genérica; auditoría de accesos e importaciones en base. Aprobado 2026-11-06 (T23).
- Cierre de la spec: README operativo con arranque local, Docker, variables, respaldo y restauración; verificación final con `manage.py test`, `ruff check .`, `makemigrations --check` y `check --deploy` en perfil de producción. Aprobado 2026-11-06 (T24).
- Limpieza final: se eliminó `legacy/` (aplicación Flask heredada); no se usa en Django ni se incluye en la imagen. Aprobado 2026-11-06.
- Alta de pedidos: al guardar se muestra el PDF FG-68 del pedido en el navegador para descargarlo o imprimirlo; el PDF se sirve `inline` y un reenvío con el mismo token muestra el mismo PDF. Aprobado 2026-11-10 (T28).
- Alta de pedidos: al guardar, el PDF FG-68 se abre en una ventana nueva y la pestaña de carga queda vacía con el aviso "Pedido guardado", lista para otro pedido; si hay validación, error o duplicado sin confirmar, no se abre la ventana y se conservan los datos. Aprobado 2026-11-10 (T29).
- Despliegue definido el 2026-11-12: servidor interno accesible por red/VPN, Dokploy ya instalado y repositorio Git privado; sin TLS por decisión del Responsable técnico (HTTP solo en red interna/VPN, sin exposición a Internet; riesgo aceptado). El proxy al que se refiere la configuración es el proxy inverso interno de Dokploy, no un proxy de Internet. Paso a paso en `docs/despliegue-servidor-interno.md`.
- Acceso definido el 2026-11-13: sesión de 8 horas desde el inicio, implementada en T36 con `SESSION_COOKIE_AGE` y un middleware que cierra aunque la cookie siga vigente; auditoría de la IP de origen detrás del proxy interno (T35); bloqueo de 15 minutos al acumular 10 fallos por IP en 15 minutos, implementado en T37 sobre `RegistroAcceso`. Descartado el límite por solicitudes en el proxy porque no distingue fallos de ingresos exitosos.

## Skills instaladas
- sdd · arnés inicial · 2026-10-09 · Responsable técnico
- sdd-init · arnés inicial · 2026-10-09 · Responsable técnico
- spec-lint · arnés inicial · 2026-10-09 · Responsable técnico
- datos-sensibles · arnés inicial · 2026-10-09 · Responsable técnico
- grill-me · arnés inicial · 2026-10-09 · Responsable técnico
- systematic-debugging · arnés inicial · 2026-10-09 · Responsable técnico
- django-security-review · biblioteca del proyecto · 2026-11-03 · Responsable técnico
- django-migrations · biblioteca del proyecto · 2026-11-03 · Responsable técnico
- django-testing · escrita para este proyecto · 2026-11-03 · Responsable técnico

## Sin skill
- Despliegue con Docker y Dokploy.
- Interfaz y accesibilidad.
- Exportaciones Excel y PDF.
En esas áreas rige solo la constitución.

## Cambios de requisitos
2026-12-28 · 001-mvp · Enmienda solicitada: se reemplaza «Pedidos de insumos» del pie derecho por «Manual de uso» con enlace al PDF del manual (también en el menú móvil), y se entrega el manual en Word y PDF con capturas reales de la aplicación, logo del hospital y datos ficticios, cubriendo alta y consulta de pedidos, importación de insumos y administración de claves por el rol Administrador. Agregados RF-57 a RF-59, CL-30 y CA-35; sin cambios de esquema. Tareas T50 a T52 cerradas y verificadas.
2026-12-17 · 001-mvp · Enmienda aprobada: se eliminan del encabezado del PDF "Sistema de Gestión de Calidad", "FG-68", la revisión y la fecha de revisión; "Sistema de Gestión de Compras" se traslada de debajo del logo a la esquina superior derecha con 12 pt, en todos los PDF. Agregados RF-54 a RF-56 y CA-34; ajustados RF-32, RNF-08, CA-19 y Q3; sin cambios de esquema.
2026-12-16 · 001-mvp · Enmienda aprobada: el correo de recuperación de clave se envía por SMTP de Gmail (`smtp.gmail.com:587`, STARTTLS, contraseña de aplicación) y la dirección del remitente se configura en el entorno en lugar de fijarse en la spec. Se reescribe RNF-17 y se agrega CA-33; el flujo de enlace de un solo uso (RF-47 a RF-51, RNF-16) no cambia. Decisión del Solicitante: no copiar la dirección institucional a spec, plan ni documentación.
2026-12-14 · 001-mvp · Enmienda aprobada: rechazo con aviso claro cuando el precio de referencia del SIDICO supera el rango permitido (9.999.999.999,99 de valor absoluto); se conserva el catálogo anterior y se indica fila y código de insumo. Agregados RF-52, RF-53, CL-29 y CA-32; sin cambios de esquema. La persona eligió mantener el rango y no ampliarlo.
2026-12-11 · 001-mvp · Enmienda aprobada: recuperación de clave por correo con enlace de un solo uso (1 h), email obligatorio en usuarios, y configuración SMTP por variables de entorno (clave como secreto; proveedor y remitente actualizados el 2026-12-16). Agregados RF-47 a RF-51, RNF-16, RNF-17, CL-24 a CL-28, CA-28 a CA-31; ajustados RF-01, RF-41 y secciones 2/3/4.
2026-11-13 · 001-mvp · RNF-13, RNF-14 y RNF-15 agregados: sesión de 8 horas, IP de origen auditada detrás del proxy interno y bloqueo de 10 fallos por IP en 15 minutos (T35–T38).
2026-11-12 · 001-mvp · Q8 actualizada: la base MariaDB pasa a un contenedor separado del servicio web con Compose, volumen persistente y respaldo desde el host (T30–T34). El 2026-11-12 se descartó el SSO/AD y se mantiene el login local de Django.
2026-11-10 · 001-mvp · RF-45 reescrito y RF-46 agregado: al guardar, el PDF se abre en una ventana nueva y el formulario queda vacío con aviso; si falla o hay duplicado sin confirmar no se abre ventana y se conservan los datos (T29).
2026-11-10 · 001-mvp · se agregó RF-45: al guardar un pedido se muestra su PDF FG-68 en el navegador para descargarlo o imprimirlo (T28).
2026-11-06 · 001-mvp · ajustes de alta y PDF: textos del buscador, búsqueda por código, sin nombre de institución y leyenda de Compras debajo del logo (T26).
2026-11-03 · 001-mvp · se retiró el seguimiento de estado del pedido; se fijó el pedido por servicio; duplicado con ventana de 48 h y aviso.
2026-11-03 · 001-mvp · clarificación: se fijaron los formatos de exportación (modelo de cotización y FG-68), la auditoría, el servicio por usuario y la disponibilidad 24 h.
2026-11-03 · 001-mvp · cambio en Etapa 3: administración de usuarios desde el panel del sistema (rol Administrador); tres roles.
2026-11-03 · 001-mvp · revisión crítica del plan: Compras carga pedidos eligiendo el servicio destinatario (RF-43) y se conserva la observación por insumo (RF-44).
2026-11-06 · 001-mvp · se corrigió Q5: el cambio de servicio de un usuario lo realiza el rol Administrador desde el panel de administración, no directo en la base.
2026-11-06 · 001-mvp · se amplió el límite del archivo de importación de catálogo de 5 MB a 20 MB (T25).
