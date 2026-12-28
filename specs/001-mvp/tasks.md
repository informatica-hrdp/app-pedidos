# Tareas 001 — MVP: Pedidos de insumos por servicio

Spec: `specs/001-mvp/spec.md` (46 RF, 12 RNF) · Plan: `specs/001-mvp/plan.md`
Regla: tests primero. Una tarea por vez, commit `Tn: descripción`, y detenerse.

## Fase 1 — Base del proyecto

- [x] **T1. Estructura Django y dependencias.** RF: — · RNF-04
  - Crear proyecto `config` y apps `cuentas`, `catalogo`, `pedidos`, `reportes`, `comun`.
  - `requirements.txt` con Django, PyMySQL, openpyxl, reportlab, gunicorn, whitenoise, python-dotenv, ruff.
  - `.env.example` sin secretos y `ruff.toml`.
  - Hecho cuando: `python manage.py check` pasa y `ruff check .` no reporta errores.

- [x] **T2. Configuración por entorno y seguridad base.** RNF-01, RNF-04, RNF-11
  - `SECRET_KEY`, `DEBUG` y `ALLOWED_HOSTS` desde entorno; zona `America/Argentina/Buenos_Aires`, `USE_TZ=True`, `LANGUAGE_CODE=es-ar`.
  - Cookies `HttpOnly`, `SameSite=Lax`, `X_FRAME_OPTIONS=DENY`, `SECURE_CONTENT_TYPE_NOSNIFF`.
  - Hecho cuando: con `DEBUG=False` y variables de entorno, `manage.py check --deploy` no muestra avisos graves.

- [x] **T3. Modelos de servicio y usuario.** RF-06, RF-26, RF-41
  - `Servicio` (nombre único, activo) y `Usuario` propio con FK `servicio` (`PROTECT`, nullable).
  - Grupos `Administrador`, `Compras`, `Servicio`.
  - Migración inicial y pruebas de modelo.
  - Hecho cuando: `manage.py test` en verde y `makemigrations --check` sin pendientes.

- [x] **T4. Administración de usuarios y servicios.** RF-41, RF-42, RNF-12
  - Registrar `Servicio` y `Usuario` en el admin, con búsqueda y filtros.
  - Probar que un usuario sin grupo no accede al admin y que los cambios quedan en `LogEntry`.
  - Hecho cuando: un administrador crea un usuario con servicio desde el admin y queda registrado el cambio.

- [x] **T5. Login, logout y registro de accesos.** RF-01 a RF-04, RNF-02, RNF-09
  - Vistas de login y logout; `RegistroAcceso` en señales `user_logged_in` y `user_login_failed`.
  - Probar credenciales inválidas (mensaje genérico), usuario inactivo, login y logout.
  - Hecho cuando: los accesos exitosos y fallidos quedan registrados y las pruebas pasan.

## Fase 2 — Permisos y catálogo

- [x] **T6a. Roles, mixins y accesos base.** RF-05, RF-42, RNF-01
  - Mixin de rol por grupo y helpers `es_servicio`, `es_compras`, `es_administrador`.
  - Matriz de pruebas rol × ruta sobre las rutas disponibles (login y admin).
  - Hecho cuando: la matriz pasa y ninguna ruta existente queda accesible sin sesión.

- [x] **T6b. Visibilidad de pedidos y matriz completa.** RF-28, RF-29, RF-34
  - `Pedido.objects.visibles_para(usuario)` con pruebas por rol y por cambio de servicio.
  - La matriz de rutas de pedidos queda cubierta en T15 con las pruebas de consulta y detalle.
  - Hecho cuando: Servicio no ve pedidos ajenos, Compras ve todos y el resto no ve nada.

- [x] **T7. Modelo de insumos.** RF-09, RNF-06
  - `Insumo` con los campos del SIDICO, único por (`insumo`, `subins`) e índices de búsqueda.
  - Hecho cuando: migración aplicada y pruebas de unicidad y búsqueda pasan.

- [x] **T8. Parser del Excel SIDICO (puro).** RF-38
  - `validar_columnas` y `parsear_filas` sin acceso a base.
  - Probar archivo válido, columnas faltantes, filas vacías y valores nulos.
  - Hecho cuando: las pruebas unitarias del parser pasan sin base de datos.

- [x] **T9. Importación atómica del catálogo.** RF-36 a RF-39, RNF-09, RNF-12
  - Vista solo para Compras, límite de 5 MB (ampliado a 20 MB en T25), `.xlsx`/`.xls`.
  - Reemplazo total en `transaction.atomic()`; en error no se toca el catálogo.
  - Registrar `ImportacionCatalogo` con usuario, filas y resultado.
  - Hecho cuando: archivo válido reemplaza, inválido conserva y sin rol responde 403.

- [x] **T10. Búsqueda de insumos.** RF-09 a RF-11, RF-40, RNF-06
  - Endpoint JSON con código, descripción y presentación; búsqueda por texto o código, máximo 40 resultados, debounce del lado del cliente.
  - Probar texto vacío, sin resultados, catálogo vacío y búsqueda por código.
  - Hecho cuando: responde en menos de 1 segundo con el catálogo de prueba y las pruebas pasan.

## Fase 3 — Pedidos

- [x] **T11. Modelos de pedido y detalle.** RF-06 a RF-08, RF-14 a RF-16, RF-23 a RF-25
  - `Pedido` (fecha, hora, servicio, solicita, necesidad, observación, firma, token único) y `PedidoDetalle`.
  - Validaciones de cantidad > 0 en el modelo; sin vistas de edición ni borrado.
  - Hecho cuando: migración aplicada y pruebas de validación de modelo pasan.

- [x] **T12. Lógica pura de pedidos.** RF-14 a RF-20
  - `normalizar_items`, `firma_pedido`, `validar_pedido`, `es_duplicado`, `ventana_duplicado`, formateos.
  - Probar bordes 47 h y 49 h, orden de insumos y cantidades distintas.
  - Hecho cuando: las pruebas unitarias pasan sin base ni request.

- [x] **T13. Alta de pedido con transacción e idempotencia.** RF-06, RF-07, RF-12, RF-13, RF-17, RF-21, RF-22, RF-43
  - Vista de alta: servicio automático para Servicio y selector obligatorio para Compras.
  - Guardado atómico del encabezado y el detalle; token único para envíos repetidos.
  - Hecho cuando: un fallo simulado en el detalle no deja encabezado y el doble envío crea un solo pedido.

- [x] **T14. Advertencia de duplicado.** RF-18 a RF-20
  - Respuesta 409 con el pedido existente; reenvío con `confirmado=True` guarda.
  - Probar 47 h advierte, 49 h no advierte, cancelar no guarda, confirmar guarda.
  - Hecho cuando: los cuatro casos pasan y el mensaje indica la fecha del pedido existente.

- [x] **T15. Consulta y detalle con permisos.** RF-23 a RF-30, RF-34, RF-35
  - Filtros por fecha, servicio (solo Compras) y necesidad; orden por fecha e id.
  - Detalle con `get_object_or_404` sobre el queryset visible; 404 para pedido ajeno o inexistente.
  - Hecho cuando: un usuario de Servicio no ve pedidos de otro servicio y Compras ve todos.

## Fase 4 — Exportaciones e interfaz

- [x] **T16. Exportación Excel (cotización).** RF-31, RF-33, RF-44, RNF-08
  - Modelo de cotización con encabezado, detalle, totales y bloques de proveedor y precios vacíos.
  - Exportación del resultado de la consulta con los mismos datos del listado.
  - Hecho cuando: el archivo se abre, tiene los campos del modelo y "Solicita" vacío queda en blanco.

- [x] **T17. Exportación PDF (FG-68).** RF-32, RF-44, RNF-08
  - Formato institucional: logo, leyenda "Sistema de Gestión de Compras" debajo del logo, bloque de calidad, tabla con "Marca" vacía, observación y firmas; sin el nombre de la institución.
  - Numeración de páginas y fecha/hora de impresión.
  - Hecho cuando: el PDF generado se compara con `docs/formatos/33001.PDF` y coincide en estructura.

- [x] **T18. Plantillas base, login y menús.** RNF-05
  - `base.html`, login, menús por rol y Tailwind compilado en `static/`.
  - Hecho cuando: login y menús se ven sin desplazamiento horizontal en 360, 768 y 1366 px.

- [x] **T19. Pantalla de nuevo pedido.** RF-09 a RF-13, RF-44, RNF-05
  - Buscador con debounce, modal de cantidad y observación, tabla de detalle y quitar ítem.
  - Validaciones visibles antes de enviar y aviso de duplicado con confirmación.
  - Hecho cuando: se carga un pedido completo desde la pantalla en escritorio y en móvil.

- [x] **T20. Pantallas de consulta y detalle.** RF-27 a RF-33, RNF-05
  - Filtros, tabla, detalle y botones de exportación.
  - Hecho cuando: los filtros y las exportaciones funcionan desde la pantalla en los tres tamaños.

- [x] **T21. Pantalla de importación de catálogo.** RF-36 a RF-39
  - Carga de archivo, resumen de importados y mensaje de error claro.
  - Hecho cuando: un archivo válido muestra el resumen y uno inválido conserva el catálogo.

## Fase 5 — Operación y cierre

- [x] **T22. Contenedor único, volumen y respaldo.** RNF-04, RNF-10
  - `Dockerfile` con Django y MariaDB, `entrypoint.sh` que inicializa la base y aplica migraciones, volumen `/var/lib/mysql` y `/respaldos`.
  - `scripts/respaldo.sh` diario con retención de 7 días; procedimiento de restauración documentado y probado una vez.
  - Hecho cuando: el contenedor arranca, sobrevive un reinicio con los datos y genera el respaldo del día.

- [x] **T23. Auditoría, logs y errores.** RNF-03, RNF-09, RNF-12
  - Plantilla `500.html` genérica, logging sin datos personales y registro de importaciones.
  - Hecho cuando: un error controlado muestra la plantilla genérica y no expone detalles internos.

- [x] **T24. Cierre de la spec.** Todos
  - `manage.py test`, `ruff check .`, `makemigrations --check`, `check --deploy` y README operativo.
  - Hecho cuando: los cuatro comandos pasan y el README explica arranque, respaldo y restauración.

- [x] **T25. Aumentar el límite de importación de catálogo a 20 MB.** RF-36, RF-38
  - Actualizar límite, mensaje de pantalla, plantilla y pruebas.
  - Hecho cuando: un archivo de 20 MB no se rechaza por tamaño y uno mayor se rechaza con el mensaje correcto.

- [x] **T26. Ajustes de textos, búsqueda por código y encabezado PDF.** RF-09, RF-10, RF-32
  - Cambiar los textos del buscador a "Agregar insumo" y "Buscar insumo"; permitir buscar por código.
  - Quitar el nombre de la institución del PDF y poner "Sistema de Gestión de Compras" debajo del logo.
  - Hecho cuando: la pantalla muestra los textos acordados, la búsqueda por código devuelve el insumo y el PDF no incluye el nombre de la institución.

- [x] **T27. Checklist de puesta en marcha.** RNF-04, RNF-10
  - Documentar variables, volúmenes, primer administrador, datos iniciales, verificación funcional, respaldo/restauración y rollback.
  - Enlazar el checklist desde el README.
  - Hecho cuando: el documento cubre el despliegue en Dokploy y queda enlazado.

- [x] **T28. Mostrar el PDF del pedido al guardar.** RF-45
  - Tras guardar, redirigir al PDF del pedido y servirlo para verlo o imprimirlo en el navegador.
  - Hecho cuando: guardar un pedido responde con una redirección a su PDF, el PDF se sirve para visualización y un doble envío muestra el mismo PDF sin crear otro pedido.

- [x] **T29. PDF en ventana nueva y formulario limpio.** RF-45, RF-46
  - Enviar el pedido con JavaScript: la respuesta trae la URL del PDF, se abre en una ventana nueva y la pestaña original queda con el formulario vacío y el aviso "Pedido guardado".
  - Si hay validación, error o duplicado sin confirmar, no abrir la ventana nueva y conservar los datos del formulario.
  - Mantener el respaldo sin JavaScript: redirección al PDF como hasta ahora.
  - Hecho cuando: guardar abre el PDF en una ventana nueva, la pestaña original queda limpia con el aviso, y un error o un duplicado sin confirmar no abre ventana ni pierde datos.

## Fase 6 — Base separada con Compose (Etapa 1)

- [x] **T30. Compose con servicios `web` y `db`.** RNF-04
  - Crear `docker-compose.yml` con `db` (imagen oficial de MariaDB, volumen persistente, healthcheck y variables) y `web` (build local, `depends_on` con `service_healthy`, puerto 8000 y mismas variables de entorno).
  - Quitar MariaDB del `Dockerfile` y del `entrypoint.sh`: el arranque espera la base, aplica migraciones y ejecuta Gunicorn como `pedidos`; sin `cron`, sin arranque de MariaDB y sin credenciales de respaldo.
  - Hecho cuando: `docker compose config` es válido, `db` queda healthy, `web` responde `/login` y la imagen web no contiene `mariadbd`.

- [x] **T31. Validar arranque en frío y reinicio del servicio web.** RNF-04, RNF-10
  - Probar el arranque desde cero, el reinicio de `web` y la aplicación de migraciones; revisar que el proceso no corra como root.
  - Hecho cuando: el arranque y el reinicio funcionan sin intervención, las migraciones quedan aplicadas, el proceso no corre como root y `manage.py test` + `ruff check .` pasan.

- [x] **T32. Respaldo diario desde el host.** RNF-10
  - Agregar `scripts/respaldo-host.sh`: `docker compose exec -T db mariadb-dump`, compresión, escritura atómica y retención de 7 días.
  - Documentar el `cron` del host y probar la restauración en una base descartable.
  - Hecho cuando: genera un `.sql.gz` restaurable, elimina respaldos de más de 7 días y no requiere datos reales.

- [x] **T33. Entorno y documentación de Compose.** RNF-04
  - Actualizar `.env.example`, `README.md`, `docs/puesta-en-marcha.md`, `docs/despliegue-servidor-interno.md`, `CHANGELOG.md` y `VERSION`.
  - Explicar `docker compose up -d --build`, variables, respaldo/restauración, actualización y despliegue en Dokploy.
  - Hecho cuando: los documentos usan Compose, no queda ningún comando de `docker run` con MariaDB embebida y `check --deploy` sigue limpio con el perfil de producción.

- [x] **T34. Verificación integral con Compose.** RNF-04, RNF-10
  - Probar login, alta de pedido, PDF, Excel, permisos, reinicio de `web`, `docker compose down` sin `-v` y restauración del respaldo.
  - Hecho cuando: la suite y el lint pasan, el volumen conserva los datos y el checklist se ejecuta solo con datos ficticios.

## Fase 7 — Endurecimiento del acceso (2026-11-12)

- [x] **T35. IP de origen detrás del proxy.** RNF-14
  - Agregar `PEDIDOS_CONFIAR_PROXY` (por defecto `0`) y `cuentas/seguridad.py` con la lectura de la primera IP válida de `X-Forwarded-For`; si el proxy no es confiable o el valor es inválido, usar `REMOTE_ADDR`.
  - Usar la misma función en `user_logged_in` y `user_login_failed` para registrar la IP auditada.
  - Probar: encabezado ignorado por defecto, usado con el proxy confiable, primera IP de una cadena, valor inválido con caída a `REMOTE_ADDR`, y registro exitoso/fallido con la IP de origen.
  - Hecho cuando: los tests pasan y no hay cambios de esquema.

- [x] **T36. Sesión absoluta de 8 horas.** RNF-13
  - Configurar `SESSION_COOKIE_AGE` en 8 horas; guardar `inicio_sesion` al autenticar y agregar un middleware que cierre la sesión al cumplirse 8 horas.
  - Probar: el login guarda el inicio, antes de 8 horas la sesión sigue activa, a las 8 horas se cierra y vuelve al login.
  - Hecho cuando: los tests pasan y una sesión vencida no accede a ninguna función autenticada.

- [x] **T37. Bloqueo de 10 fallos por IP.** RNF-15
  - Contar los fallos de `RegistroAcceso` por IP desde el último ingreso exitoso; si hay 10 en 15 minutos, `IngresarView.post` responde 429 con mensaje genérico sin autenticar ni registrar el intento rechazado.
  - Probar: 9 fallos no bloquean, el intento 11 se rechaza, a los 15 minutos se permite, un ingreso exitoso reinicia el conteo y el intento rechazado no extiende el bloqueo.
  - Hecho cuando: los tests pasan y un intento bloqueado no crea un `RegistroAcceso` nuevo.

- [x] **T38. Documentación y verificación del endurecimiento.** RNF-13, RNF-14, RNF-15
  - Actualizar `.env.example`, `docker-compose.yml`, README y `docs/despliegue-servidor-interno.md` con `PEDIDOS_CONFIAR_PROXY`, la sesión de 8 horas y el bloqueo de 10 fallos.
  - Ejecutar `python manage.py test`, `ruff check .`, `makemigrations --check` y `check --deploy` con el perfil de producción.
  - Hecho cuando: la suite y el lint pasan, no hay migraciones pendientes y la documentación coincide con el comportamiento.

## Enmienda 2026-12-11: recuperación de clave por correo (spec aprobada)

- [x] **T39. Configuración de correo y rutas de recuperación.** RNF-17, RF-47
  - Agregar settings SMTP por variables de entorno (`EMAIL_*`, `DEFAULT_FROM_EMAIL`) con backend de consola por defecto en desarrollo y SMTP en producción; fijar `PASSWORD_RESET_TIMEOUT=3600`.
  - Agregar rutas `password_reset/` (solicitud, hecho, confirmar `<uidb64>/<token>`, completo) en `config/urls.py` usando vistas built-in de Django.
  - Actualizar `.env.example` y `docker-compose.yml` con las variables nuevas (sin secretos).
  - Hecho cuando: las rutas responden y la configuración se lee por entorno; tests de configuración/rutas pasan.

- [x] **T40. Email obligatorio en administración de usuarios.** RF-41, RF-51
  - Hacer obligatorio el email en el alta/edición de usuarios en admin (formulario), con mensaje claro.
  - Probar: crear/editar usuario sin email falla; con email ficticio guarda; usuario existente sin email puede seguir iniciando sesión (sin migración destructiva).
  - Hecho cuando: los tests pasan y el admin no permite guardar usuarios sin correo.

- [x] **T41. Plantillas y flujo de restablecimiento de clave.** RF-47, RF-48, RF-49, RF-50, RNF-16
  - Agregar plantillas en español para solicitar correo, mensaje genérico enviado, ingresar nueva clave, enlace inválido/vencido y clave cambiada; agregar enlace “Olvidé mi clave” en el login.
  - Probar con `mail.outbox`: usuario activo con correo ficticio recibe enlace; correo no registrado muestra el mismo mensaje y no envía mail; enlace válido permite cambiar clave e iniciar sesión; enlace inválido/vencido/usado se rechaza.
  - Hecho cuando: los tests pasan y el flujo completo funciona sin revelar existencia de usuarios.

- [x] **T42. Documentación y verificación del cambio.** RNF-17
  - Actualizar README, `docs/despliegue-servidor-interno.md` y `docs/puesta-en-marcha.md` con variables SMTP, remitente y nota de contraseña de aplicación (secreto).
  - Ejecutar `python manage.py test`, `ruff check .`, `python manage.py makemigrations --check`.
  - Hecho cuando: tests/lint/check pasan y la documentación coincide con la configuración.

## Enmienda 2026-12-14: precio de referencia fuera de rango (spec aprobada)

- [x] **T43. Validar rango del precio de referencia e informar fila y código.** RF-38, RF-52, RF-53, CL-29, CA-32
  - Agregar validación pura en `catalogo/services.py`: precio de referencia con valor absoluto mayor a 9.999.999.999,99 produce error con fila y código de insumo.
  - Probar en `test_services.py` (límite, fuera de rango positivo y negativo) y en `test_importacion.py` (catálogo anterior intacto, rechazo registrado y detalle con fila/código).
  - Hecho cuando: los tests pasan, `ruff check .` y `makemigrations --check` están en verde.

## Enmienda 2026-12-16: remitente y proveedor SMTP configurables (spec aprobada)

- [x] **T44. Pruebas del nuevo remitente y proveedor SMTP (rojo).** RNF-17, CA-33
  - Actualizar `cuentas/tests/test_recuperacion_clave.py`: defaults de Gmail (`smtp.gmail.com:587`, STARTTLS) y marcador `<REMITENTE_CONFIGURADO>` como remitente.
  - Probar que el remitente configurado se usa en el mensaje y que no queda dirección real del remitente anterior en archivos versionados (correos de prueba ficticios).
  - Hecho cuando: los tests nuevos fallan con la configuración actual y no escriben direcciones reales.

- [x] **T45. Configuración SMTP y documentación (verde).** RNF-17, CA-33
  - Cambiar defaults en `config/settings.py` y `docker-compose.yml`; actualizar `.env.example`, README, `docs/puesta-en-marcha.md` y `docs/despliegue-servidor-interno.md` con el marcador y la nota de contraseña de aplicación de Gmail.
  - Quitar la dirección anterior de `plan.md`, `MEMORY.md` y cualquier otro archivo versionado; no tocar `.env` ni credenciales.
  - Hecho cuando: los tests de T44 pasan y la búsqueda de la dirección anterior no da resultados en archivos versionados.

- [x] **T46. Verificación de cierre de la enmienda.** RNF-17, CA-33
  - Ejecutar `python manage.py test`, `ruff check .`, `python manage.py makemigrations --check` y `check --deploy` con perfil de producción.
  - Dejar registrado que el envío real con la cuenta configurada lo verifica la persona responsable fuera del repositorio.
  - Hecho cuando: todos los checks pasan y el registro queda actualizado en `MEMORY.md`.

## Enmienda 2026-12-17: encabezado del PDF FG-68 (spec aprobada)

- [x] **T47. Pruebas del encabezado nuevo (rojo).** RF-54, RF-55, RF-56, CA-34
  - Actualizar `reportes/tests/test_pdf.py`: la leyenda se dibuja con Helvetica 12 y alineada al extremo derecho; no se dibuja debajo del logo; el contenido no incluye "Sistema de Gestión de Calidad", "FG-68", "Rev. 0" ni "Fecha de revisión".
  - Comprobar el encabezado en el PDF exportado desde el detalle y en el PDF devuelto al guardar, con datos ficticios.
  - Hecho cuando: los tests nuevos fallan con el encabezado actual y no se tocó código de producción.

- [x] **T48. Encabezado del PDF (verde).** RF-32, RF-54, RF-55, RF-56, RNF-08, CA-19, CA-34
  - Cambiar `reportes/pdf.py`: dibujar `SISTEMA` con Helvetica 12 en el extremo derecho, en la fila del bloque anterior; quitar el dibujo debajo del logo y las constantes del bloque de calidad; conservar "Impreso", la línea horizontal y la numeración de páginas.
  - Actualizar `docs/decisiones-tecnicas.md`, `docs/puesta-en-marcha.md`, `CHANGELOG.md` y README si mencionan el encabezado viejo; sin datos reales.
  - Hecho cuando: los tests de T47 pasan y no queda referencia al bloque eliminado en archivos versionados.

- [x] **T49. Verificación de cierre de la enmienda.** RF-54, RF-55, RF-56, CA-34
  - Ejecutar `python manage.py test`, `ruff check .`, `python manage.py makemigrations --check` y `check --deploy` con perfil de producción.
  - Registrar la enmienda y el resultado en `MEMORY.md`.
  - Hecho cuando: todos los checks pasan y el registro queda actualizado.

## Trazabilidad RF/RNF → tareas

| Requisito | Tareas |
|-----------|--------|
| RF-01, RF-02, RF-03, RF-04 | T5 |
| RF-05 | T6 |
| RF-06 | T3, T13 |
| RF-07 | T11, T13 |
| RF-08 | T11, T13 |
| RF-09 | T7, T10, T26 |
| RF-10, RF-11 | T10, T26 |
| RF-12, RF-13 | T19 |
| RF-14, RF-15, RF-16 | T11, T12 |
| RF-17 | T13 |
| RF-18, RF-19, RF-20 | T12, T14 |
| RF-21, RF-22 | T13 |
| RF-23, RF-24 | T11, T15 |
| RF-25, RF-26 | T3, T11, T15 |
| RF-27, RF-28, RF-29, RF-30 | T15 |
| RF-31, RF-33 | T16 |
| RF-32 | T17, T26 |
| RF-34, RF-35 | T15 |
| RF-36, RF-37, RF-38, RF-39 | T8, T9, T21, T25 |
| RF-40 | T10 |
| RF-41 | T3, T4 |
| RF-42 | T4, T6 |
| RF-43 | T13 |
| RF-44 | T16, T17, T19 |
| RF-45 | T28, T29 |
| RF-46 | T29 |
| RNF-01 | T6 |
| RNF-02 | T5 |
| RNF-03 | T23 |
| RNF-04 | T2, T22, T27, T30, T31, T33, T34 |
| RNF-05 | T18, T19, T20 |
| RNF-06 | T7, T10 |
| RNF-07 | T13 |
| RNF-08 | T16, T17 |
| RNF-09 | T5, T9, T23 |
| RNF-10 | T22, T27, T32, T34 |
| RNF-11 | T2 |
| RNF-12 | T4, T9, T23 |
| RNF-13 | T36, T38 |
| RNF-14 | T35, T38 |
| RNF-15 | T37, T38 |
| RF-47 | T39, T41 |
| RF-48 | T41 |
| RF-49 | T41 |
| RF-50 | T41 |
| RF-51 | T40 |
| RNF-16 | T41 |
| RNF-17 | T39, T42, T44, T45, T46 |
| CA-33 | T44, T45, T46 |
| RF-52, RF-53, CL-29, CA-32 | T43 |
| RF-32, RF-54, RF-55, RF-56, RNF-08, CA-19, CA-34 | T47, T48, T49 |

## Enmienda 2026-12-28: enlace «Manual de uso» y manual con capturas reales (spec y plan aprobados)

- [x] **T50. Pruebas del pie «Manual de uso» y de los archivos del manual (rojo).** RF-57, RF-58, RF-59, CL-30, CA-35
  - Agregar en `comun/tests/test_interfaz.py` pruebas por rol: el pie muestra «Manual de uso» con destino `/static/manual/manual-usuario-pedidos.pdf` y ya no muestra «Pedidos de insumos» en el pie; el enlace está también en el menú móvil.
  - Probar que `static/manual/manual-usuario-pedidos.pdf` es encontrado por los finders de estáticos y tiene estructura PDF válida con al menos 5 páginas.
  - Validar por fuera del contenedor (`.dockerignore` excluye `docs/`) que `docs/manual-usuario-pedidos.docx` sea OOXML válido con 7 capturas, que `docs/manual-usuario-pedidos.pdf` sea igual al PDF enlazado y que el texto no contenga datos reales de personas.
  - Hecho cuando: los tests nuevos fallan con la plantilla o sin el PDF enlazado y no usan datos reales.

- [x] **T51. Pie con «Manual de uso» y manual con capturas reales (verde).** RF-57, RF-58, RF-59, CL-30, CA-35
  - Reemplazar «Pedidos de insumos» por el enlace «Manual de uso» en el pie derecho de `templates/base.html` y agregarlo al menú móvil.
  - Regenerar `docs/manual-usuario-pedidos.docx` y `static/manual/manual-usuario-pedidos.pdf` (más copia en `docs/`) con 7 capturas reales de la app tomadas en entorno descartable con datos ficticios y el logo del hospital, cubriendo ingreso, alta y consulta de pedidos, importación de catálogo y administración de claves.
  - Hecho cuando: los tests de T50 pasan y el PDF responde HTTP 200 `application/pdf` en el entorno local.

- [x] **T52. Verificación de cierre de la enmienda.** RF-57, RF-58, RF-59, CL-30, CA-35
  - Ejecutar `python manage.py test`, `ruff check .`, `python manage.py makemigrations --check` y `check --deploy` con perfil de producción.
  - Registrar la enmienda, los checks y el estado del despliegue en `MEMORY.md`.
  - Hecho cuando: todos los checks pasan y el registro queda actualizado; el commit, push y redespliegue quedan a cargo de la persona responsable.

## Trazabilidad RF/RNF → tareas (continuación)

| Requisito | Tareas |
|-----------|--------|
| RF-57, RF-58, RF-59, CL-30, CA-35 | T50, T51, T52 |
