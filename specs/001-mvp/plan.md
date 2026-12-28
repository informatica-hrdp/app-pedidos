# Plan 001 — MVP: Pedidos de insumos por servicio

Spec: `specs/001-mvp/spec.md` (51 RF, 17 RNF; enmienda recuperación de clave aprobada 2026-12-11)
Stack: Python + Django + MariaDB, Docker Compose con `web` y `db` separados, Dokploy
Estado: vigente (enmienda de recuperación de clave en planificación)

## 1. Componentes y archivos

| Componente | Archivos | Responsabilidad |
|-----------|----------|-----------------|
| Configuración | `config/settings.py`, `config/urls.py`, `config/wsgi.py`, `manage.py` | Settings por variables de entorno, ruteo raíz, punto de entrada |
| Cuentas | `cuentas/models.py`, `cuentas/views.py`, `cuentas/signals.py`, `cuentas/seguridad.py`, `cuentas/middleware.py`, `cuentas/admin.py`, `cuentas/tests/` | Usuario con servicio, login/logout, IP de origen, bloqueo por intentos, duración de sesión, registro de accesos, grupos y admin |
| Servicios | `cuentas/models.py` (`Servicio`) | Catálogo de servicios y su estado |
| Catálogo | `catalogo/models.py`, `catalogo/services.py` (puro), `catalogo/views.py`, `catalogo/forms.py`, `catalogo/tests/` | Insumos, importación SIDICO, búsqueda |
| Pedidos | `pedidos/models.py`, `pedidos/services.py` (puro), `pedidos/views.py`, `pedidos/forms.py`, `pedidos/tests/` | Alta, validación, duplicados, consulta y detalle |
| Reportes | `reportes/excel.py`, `reportes/pdf.py`, `reportes/tests/` | Exportaciones Excel (cotización) y PDF (FG-68) |
| Común | `comun/permisos.py`, `comun/templatetags/`, `comun/tests/` | Mixins de rol, filtros de plantilla, utilidades |
| Interfaz | `templates/`, `static/` (CSS compilado, logo) | Pantallas adaptables |
| Operación | `docker-compose.yml`, `Dockerfile`, `entrypoint.sh`, `scripts/respaldo-host.sh`, `requirements.txt`, `.env.example`, `ruff.toml` | Servicios `web` y `db`, arranque del servicio web, respaldo diario desde el host, dependencias y lint |

## 2. Modelo de datos y cambios de esquema

| Modelo | Campos | Reglas |
|--------|--------|--------|
| `Servicio` | `nombre` (único), `activo` | No se elimina si tiene pedidos (`PROTECT`) |
| `Usuario` (AbstractUser) | `servicio` (FK, nullable, `PROTECT`), `first_name`, `last_name`, `is_active` | Un solo servicio; grupos `Administrador`, `Compras`, `Servicio` |
| `Insumo` | `insumo` (código), `subins`, `descripcion`, `presentacion`, `solicitado`, `precio_ref`, `estado` | Único por (`insumo`, `subins`) |
| `Pedido` | `fecha`, `hora`, `servicio` (FK), `solicita` (blank), `necesidad`, `observacion` (blank), `firma` (char 64), `token` (uuid, único), `creado_en` | `fecha`/`hora` las pone el servidor; `numero` visible = `id` |
| `PedidoDetalle` | `pedido` (FK, `CASCADE`), `codigo`, `subins`, `descripcion`, `unidad` (blank), `presentacion`, `cantidad` (Decimal 12,3) | `cantidad > 0` validado en modelo y en servicio; la descripción incluye la observación por insumo (RF-44) |
| `RegistroAcceso` | `usuario` (nullable), `usuario_intentado`, `resultado`, `fecha_hora`, `ip` | Auditoría de login (RNF-09, RNF-14); fuente del conteo de fallos por IP (RNF-15) |
| `ImportacionCatalogo` | `usuario`, `fecha_hora`, `archivo`, `filas`, `resultado`, `detalle` | Auditoría de importaciones (RNF-09, RNF-12) |

- `Necesidad` es `TextChoices` con los seis valores y prefijo numérico para mostrar ("1. Prioridad Baja"…).
- `Pedido.firma` guarda el hash del contenido normalizado para detectar duplicados sin recorrer todos los pedidos.
- Sin migración de datos: la base arranca vacía (decisión de Etapa 3).
- Sin cambios de esquema para RNF-13, RNF-14 y RNF-15: se usan la sesión y `RegistroAcceso`.
- Índices: (`servicio`, `fecha`), (`servicio`, `firma`, `fecha`), `token` único.

## 3. Lógica de negocio en funciones puras

En `pedidos/services.py`, sin acceso a base ni a request:

- `normalizar_items(items) -> list[tuple]`: ordena y normaliza código, subinsumo y cantidad.
- `firma_pedido(servicio_id, items) -> str`: SHA-256 de la representación normalizada.
- `validar_pedido(datos, items) -> list[str]`: devuelve todos los motivos de rechazo (RF-14, RF-15, RF-16).
- `es_duplicado(firma, pedidos_recientes) -> Pedido | None`: recibe la lista ya filtrada por servicio y ventana de 48 h.
- `ventana_duplicado(ahora) -> datetime`: `ahora - 48 h`, con zona horaria de la institución.
- `formatear_necesidad(valor) -> str`: "1. Prioridad Baja".
- `formatear_solicita(valor) -> str`: valor o cadena vacía (Q6).

En `catalogo/services.py`:

- `validar_columnas(encabezados) -> list[str]`: columnas faltantes del Excel SIDICO.
- `parsear_filas(filas) -> list[dict]`: normaliza y descarta filas vacías; devuelve errores por fila.
- `resumen_importacion(total, importados, errores) -> dict`: mensaje para la pantalla.

En `cuentas/seguridad.py`, sin acceso a base ni a request:

- `ip_desde_encabezado(x_forwarded_for, remote_addr, confiar_proxy) -> str | None`: toma la primera IP válida del encabezado solo si el proxy es confiable; si no, usa `remote_addr`.
- `sesion_vencida(inicio, ahora, horas=8) -> bool`: compara el inicio de sesión con el momento actual.
- `calcular_bloqueo(fechas_fallos, ahora, limite=10, ventana_min=15) -> datetime | None`: devuelve hasta cuándo bloquea una IP, o `None` si no corresponde.

Todas se prueban sin base de datos ni servidor.

## 4. Algoritmo principal (pseudocódigo)

### Ingreso

```
POST /login (usuario, clave)
1. ip = ip_desde_encabezado(X-Forwarded-For, REMOTE_ADDR, PEDIDOS_CONFIAR_PROXY)
2. Si hay 10 fallos de esa IP en los últimos 15 min desde el último ingreso exitoso:
     responder 429 con mensaje genérico; no autenticar ni registrar un fallo nuevo (RNF-15)
3. Autenticar con usuario y clave
4. Si falla → registrar RegistroAcceso(fallido, ip) y responder el error genérico
5. Si es exitoso → registrar RegistroAcceso(exitoso, ip), guardar inicio_sesion en la sesión
6. En cada solicitud autenticada, si pasaron 8 h desde inicio_sesion → cerrar la sesión (RNF-13)
```

### Guardar pedido

```
POST /pedidos/nuevo (token, servicio?, necesidad, solicita, observacion, items[])
1. Exigir sesión y rol Servicio o Compras  → si no, 403
2. servicio = usuario.servicio si el rol es Servicio; si el rol es Compras, el servicio
   elegido en el formulario (obligatorio y activo)  → si falta, 400 (RF-06, RF-17, RF-43)
3. Si ya existe un Pedido con el mismo token → devolver ese pedido (sin crear otro)
4. errores = validar_pedido(...)  → si hay, responder 400 con la lista
5. firma = firma_pedido(servicio, items)
6. duplicado = buscar Pedido(servicio, firma, fecha >= ahora-48h)
7. Si duplicado y no viene confirmado=True → responder 409 con el aviso (RF-18)
8. En transaction.atomic():
     insertar Pedido(fecha=hoy, hora=ahora, servicio=servicio, firma, token)
     insertar PedidoDetalle por cada item (descripción con observación por insumo)
   Si falla cualquier inserción → rollback total (RF-21, RF-22)
9. Responder según el modo de envío:
   - Con JavaScript: 201 JSON con la URL del PDF; el navegador la abre en una ventana
     nueva y recarga el formulario vacío con el aviso "Pedido guardado" (RF-45)
   - Sin JavaScript (respaldo): redirigir al PDF del pedido guardado
   Si hubo validación, error o duplicado sin confirmar: 400/409 y no se abre la ventana
   nueva; los datos del formulario se conservan (RF-46)
```

### Consulta y exportación

```
GET /pedidos?desde&hasta&servicio&necesidad
1. qs = Pedido.objects.con_detalles()
2. Si no es Compras → qs = qs.filter(servicio=usuario.servicio)   (RF-28)
3. Aplicar filtros de fecha y necesidad; servicio solo para Compras (RF-27, RF-29)
4. Ordenar por fecha y id descendente
```

### Importar catálogo

```
POST /catalogo/importar (archivo)   [solo Compras]
1. Validar extensión .xlsx/.xls y tamaño <= 20 MB
2. encabezados = leer primera fila; faltantes = validar_columnas(...)
3. Si faltantes → 400 y no tocar el catálogo (RF-38)
4. filas, errores = parsear_filas(...)
5. Si errores → 400 con detalle y no tocar el catálogo
6. En transaction.atomic(): borrar Insumo y bulk_create de las filas
7. Registrar ImportacionCatalogo(usuario, filas, resultado)
8. Responder resumen (RF-37)
```

### Respaldo diario

```
cron del host (03:00): docker compose exec -T db mariadb-dump -> respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz
borrar respaldos con más de 7 días
```

## 5. Interfaz y flujos

| Pantalla | Ruta | Rol | Contenido |
|----------|------|-----|-----------|
| Login | `/login` | Público | Usuario y clave |
| Inicio | `/` | Todos | Redirige según grupo |
| Nuevo pedido | `/pedidos/nuevo` | Servicio, Compras | Servicio de solo lectura para Servicio y selector obligatorio para Compras; necesidad, solicita, observación, buscador y detalle |
| Búsqueda | `/api/insumos?q=` | Autenticados | JSON con código, descripción y presentación; búsqueda por texto o código |
| Consulta | `/pedidos` | Todos | Filtros y tabla; Compras elige servicio |
| Detalle | `/pedidos/<id>` | Dueño o Compras | Encabezado y detalle |
| PDF del pedido | `/pedidos/<id>/pdf` | Dueño o Compras | FG-68; se sirve para descargar o imprimir (RF-45) |
| Importar catálogo | `/catalogo/importar` | Compras | Archivo y resumen |
| Administración | `/admin/` | Administrador | Usuarios, servicios y grupos |

- Buscador con debounce de 300 ms; modal de cantidad con Escape y Enter.
- Tabla de detalle con código, subinsumo, descripción, presentación, cantidad y quitar.
- Mensajes de validación junto al campo; al guardar se abre el PDF del pedido en una ventana nueva y la ventana de carga queda vacía con el aviso "Pedido guardado".
- Aviso de duplicado como confirmación explícita antes de reenviar con `confirmado=True`; si no se confirma, no se abre ninguna ventana nueva y los datos se conservan.
- Diseño adaptable con Tailwind **compilado y versionado** en `static/` (sin CDN, por la red interna).

## 6. Seguridad, permisos y auditoría

Revisión con `django-security-review` aplicada al diseño:

1. **Permisos:** todas las vistas con `LoginRequiredMixin`; mixin de rol por grupo. `/login` es la única pública. El admin exige `is_staff` y grupo Administrador.
2. **Autorización por objeto:** queryset `Pedido.objects.visibles_para(usuario)`; detalle y exportaciones con `get_object_or_404` sobre ese queryset (RF-34).
3. **CSRF:** middleware activo; todos los POST con `{% csrf_token %}`; sin `csrf_exempt`.
4. **SQL:** solo ORM. Sin `raw()` ni `extra()`.
5. **Plantillas:** sin `|safe` ni `mark_safe` sobre datos de usuario; autoescape activo.
6. **Archivos subidos:** extensión y tipo validados, tamaño máximo 20 MB, procesados en memoria, no se guardan ni se sirven.
7. **Configuración:** `DEBUG=False`, `ALLOWED_HOSTS` desde entorno, `SECRET_KEY` desde entorno, cookies `HttpOnly` y `SameSite=Lax`, `SECURE_CONTENT_TYPE_NOSNIFF`, `X_FRAME_OPTIONS=DENY`, `check --deploy` sin avisos graves.
8. **Auditoría:** `RegistroAcceso` en `user_logged_in` y `user_login_failed`, con la IP de origen; `ImportacionCatalogo` en cada importación; `LogEntry` del admin para altas y cambios de usuario.
9. **Logs y errores:** logger sin datos personales; plantilla `500.html` genérica; nunca se devuelve `str(e)` al usuario.
10. **Dependencias:** solo las aprobadas en este plan.
11. **IP de origen:** solo se confía en `X-Forwarded-For` cuando `PEDIDOS_CONFIAR_PROXY=1`; se toma la primera IP válida y, ante un valor inválido o ausente, se usa `REMOTE_ADDR`. El puerto del servicio `web` no debe quedar accesible directo si se confía en el proxy.
12. **Bloqueo por intentos:** se cuentan los fallos de `RegistroAcceso` por IP desde el último ingreso exitoso; al llegar a 10 en 15 minutos, `IngresarView.post` responde 429 sin volver a autenticar ni registrar el intento rechazado. Un ingreso exitoso reinicia el conteo.
13. **Duración de sesión:** `SESSION_COOKIE_AGE` de 8 horas y un middleware que cierra la sesión a las 8 horas desde `inicio_sesion`, aunque la cookie siga vigente.

## 7. Decisiones con alternativa descartada

| Decisión | Alternativa descartada | Motivo |
|----------|------------------------|--------|
| Usuario propio con FK a `Servicio` desde el inicio | Perfil separado o usar `first_name` como servicio | Evita la ambigüedad actual entre persona y servicio; cambiarlo después es costoso |
| `Pedido.firma` persistida | Calcular duplicados recorriendo todos los pedidos | Consulta indexada y simple con el volumen previsto |
| `token` único por formulario | Solo ventana de 5 s | Garantiza un pedido por envío incluso con reintentos lentos (RF-20) |
| `Necesidad` como `TextChoices` | Tabla de necesidades | Seis valores fijos aprobados; menos tablas y migraciones |
| Número de pedido = `id` | Secuencia anual independiente | La spec no pide numeración por año |
| Compras elige el servicio destinatario | Servicio fijo del usuario para todos los roles | Compras carga pedidos para cualquier servicio (RF-43) |
| Observación por insumo concatenada a la descripción | Campo propio `observacion_item` | Conserva el comportamiento actual sin agregar columnas (RF-44) |
| Tailwind compilado y versionado | CDN | La red interna puede no tener salida a internet |
| `openpyxl` y `reportlab` directos | `pandas` para Excel | Menos peso y control total del formato |
| PyMySQL como driver | `mysqlclient` | Evita compilar en Windows; ya está instalado. Riesgo aceptado y anotado |
| Gunicorn + Whitenoise | Servir estáticos con nginx aparte | El servicio web no necesita un servidor de estáticos adicional; la base va en su propio servicio |
| Sesiones en base | Sesiones en cookie firmada | Permite revocar sesiones y auditar |
| Base de datos en un servicio separado | MariaDB dentro de la imagen web | Aísla la base, permite actualizar la aplicación sin tocar los datos y respaldar desde el host |
| Imagen oficial de MariaDB con healthcheck | Instalar MariaDB en la imagen web | Menos mantenimiento, arranque estándar y `depends_on` confiable |
| Respaldo desde el host con `mariadb-dump` contra `db` | `cron` y respaldo dentro del contenedor web | El respaldo no depende de que la aplicación esté sana y no mezcla credenciales con el servicio web |
| Zona `America/Argentina/Buenos_Aires`, `USE_TZ=True` | UTC en pantalla | Coincide con RNF-11 |
| Al guardar se abre el PDF en una ventana nueva y la ventana de carga queda vacía con aviso | Redirigir la misma pestaña al PDF o mostrar una pantalla intermedia con enlaces | Permite imprimir o descargar sin perder el formulario y cargar otro pedido enseguida (RF-45) |
| Envío con `fetch` y pestaña reservada antes de guardar | `target="_blank"` en el formulario o `window.open` al recibir la respuesta | La pestaña se abre dentro del gesto del usuario (no la bloquea el navegador) y solo se navega al PDF si el guardado fue exitoso (RF-46) |
| Sesión absoluta de 8 horas con `inicio_sesion` | Solo `SESSION_COOKIE_AGE` | La cookie se renueva al guardar la sesión; el middleware garantiza el corte a las 8 horas desde el ingreso (RNF-13) |
| IP de origen desde `X-Forwarded-For` solo con proxy confiable | Confiar siempre en el encabezado | Evita que un cliente directo falsifique la IP auditada o evada el bloqueo (RNF-14) |
| Bloqueo de 10 fallos por IP en la aplicación | Rate limit por solicitudes en el proxy | El proxy no distingue un login fallido de uno exitoso; la auditoría sí (RNF-15) |

**Dependencias nuevas que requieren aprobación:** `Django`, `PyMySQL`, `openpyxl`, `reportlab`, `gunicorn`, `whitenoise`, `python-dotenv`, `ruff` (desarrollo). Aprobadas el 2026-11-03: `gunicorn` y `whitenoise`; el resto ya estaba en el stack.

## 8. Estrategia de tests

| Nivel | Qué cubre | Archivo |
|-------|-----------|---------|
| Unitarias puras | Validaciones, firma, ventana de 48 h, formateos, parseo de Excel | `pedidos/tests/test_services.py`, `catalogo/tests/test_services.py` |
| Permisos | Matriz rol × ruta (pública, servicio, compras, admin) | `comun/tests/test_permisos.py` |
| Autorización por objeto | Pedido de otro servicio: 404 en detalle y exportaciones | `pedidos/tests/test_acceso.py` |
| Alta de pedido | Sin insumos, cantidad 0/negativa/no numérica, necesidad vacía, guardado correcto | `pedidos/tests/test_alta.py` |
| Duplicados | 47 h advierte, 49 h no advierte, cancelar no guarda, confirmar guarda | `pedidos/tests/test_duplicados.py` |
| Atomicidad e idempotencia | Falla en detalle → rollback; doble envío con mismo token → un pedido | `pedidos/tests/test_atomicidad.py` |
| Catálogo | Archivo válido reemplaza, inválido conserva, interrumpido conserva, sin rol rechaza | `catalogo/tests/test_importacion.py` |
| Exportaciones | Excel con campos vacíos de proveedor y precios; PDF con formato y "Solicita" vacío | `reportes/tests/test_excel.py`, `reportes/tests/test_pdf.py` |
| PDF al guardar | Envío con JavaScript devuelve JSON con la URL del PDF, se abre en ventana nueva y el formulario queda vacío con aviso; error o duplicado no abre ventana y conserva los datos | `pedidos/tests/test_alta.py`, `pedidos/tests/test_duplicados.py`, `reportes/tests/test_pdf.py` |
| Auditoría | Login exitoso y fallido registrados; importación registrada | `cuentas/tests/test_auditoria.py` |
| Seguridad de acceso | IP real detrás del proxy, bloqueo a los 10 fallos por IP en 15 min y cierre de sesión a las 8 h | `cuentas/tests/test_seguridad_login.py` |
| Fechas y zona | Fecha y hora en zona de la institución | `pedidos/tests/test_fechas.py` |

- Datos ficticios: `Persona Prueba 01`, `Servicio Prueba`, `Insumo Prueba`.
- Comando de cierre: `python manage.py test`, `ruff check .`, `makemigrations --check`, `check --deploy`.
- La suite debe correr en menos de un minuto.

## 9. Trazabilidad RF/RNF → componente

| Requisitos | Componente |
|------------|-----------|
| RF-01 a RF-05 | `cuentas` (login, logout, permisos) |
| RF-06 a RF-08, RF-17, RF-43 | `pedidos` (alta, servicio, necesidad) |
| RF-09 a RF-13 | `catalogo` (búsqueda) y `pedidos` (detalle) |
| RF-14 a RF-16, RF-44 | `pedidos/services.py` (validaciones) y `pedidos` (detalle) |
| RF-18 a RF-20 | `pedidos/services.py` (duplicados e idempotencia) |
| RF-21, RF-22 | `pedidos/views.py` (transacción) |
| RF-23, RF-24 | `pedidos` (modelo sin endpoints de edición ni borrado) |
| RF-25, RF-26 | `pedidos` (fecha/hora y servicio) |
| RF-27 a RF-30 | `pedidos/views.py` (consulta y detalle) |
| RF-31 a RF-33 | `reportes` (Excel y PDF) |
| RF-34, RF-35 | `comun/permisos.py`, `pedidos/views.py` |
| RF-36 a RF-40 | `catalogo` (importación y búsqueda) |
| RF-41, RF-42 | `cuentas/admin.py`, `cuentas/views.py` |
| RF-45, RF-46 | `pedidos/views.py` (respuesta JSON o redirección tras guardar), `pedidos/static` (ventana nueva y formulario limpio) y `reportes/views.py` (PDF en el navegador) |
| RNF-01, RNF-02 | `comun/permisos.py`, `config/settings.py` |
| RNF-03, RNF-09 | `config/settings.py` (logs), `cuentas/signals.py` |
| RNF-04 | `docker-compose.yml`, `Dockerfile`, `config/settings.py` (`ALLOWED_HOSTS`) |
| RNF-05 | `templates/`, `static/` |
| RNF-06 | `catalogo` (índices y límite de resultados) |
| RNF-07 | `pedidos/views.py` (transacción) |
| RNF-08 | `reportes` |
| RNF-10 | `docker-compose.yml`, `entrypoint.sh`, `scripts/respaldo-host.sh` |
| RNF-11 | `config/settings.py` (`TIME_ZONE`), `comun/templatetags/` |
| RNF-12 | `cuentas/admin.py` (`LogEntry`), `catalogo` (registro de importación) |
| RNF-13 | `config/settings.py`, `cuentas/middleware.py` |
| RNF-14 | `cuentas/seguridad.py`, `cuentas/signals.py`, `config/settings.py` (`PEDIDOS_CONFIAR_PROXY`) |
| RNF-15 | `cuentas/seguridad.py`, `cuentas/views.py`, `RegistroAcceso` |
| RF-47 a RF-50 | `config/urls.py`, `templates/registration/*`, `config/settings.py` (email/reset timeout) |
| RF-51, RF-41 | `cuentas/admin.py`, `cuentas/forms.py` (o validación en admin) |
| RNF-16 | `config/settings.py` (`PASSWORD_RESET_TIMEOUT`), vistas built-in de Django |
| RNF-17 | `config/settings.py`, `.env.example`, `docker-compose.yml`, docs de despliegue |

## 10. Riesgos y puntos a resolver antes de las tareas

1. **Dependencias:** `gunicorn` y `whitenoise` aprobadas el 2026-11-03. Cualquier otra requiere aprobación.
2. **PyMySQL** frente a `mysqlclient`: se acepta PyMySQL por Windows; si aparece un problema de compatibilidad, se cambia a `mysqlclient` con aprobación.
3. **Respaldo sin verificación automática:** se revisa la carpeta a mano y no hay aviso si falla. Riesgo aceptado por el Solicitante; el procedimiento de restauración queda documentado y se prueba una vez antes de la puesta en marcha.
4. **Base separada con volumen:** el volumen de `db` debe sobrevivir a `docker compose down`; nunca se usa `down -v` sobre datos reales y una actualización de imagen se prueba antes de tocar el servidor.
5. **Bloqueo por IP compartida:** varias personas detrás de un mismo NAT pueden compartir IP; con `PEDIDOS_CONFIAR_PROXY=1` se usa la IP de origen y el riesgo se reduce. Si el proxy no está configurado, 10 fallos pueden bloquear a todo el conjunto. Se documenta en el despliegue.
5. **Tailwind compilado:** requiere un paso de compilación en desarrollo; se versiona el CSS resultante.
6. **Listado de usuarios inicial:** no está disponible; se cargan a mano por el admin.
7. **Observación por insumo concatenada:** la descripción guardada queda como copia del momento de la carga; no se actualiza si cambia el catálogo.

## 11. Enmienda 2026-12-11: recuperación de clave por correo

### 1. Componentes y archivos

| Componente | Archivos | Responsabilidad |
|-----------|----------|-----------------|
| Configuración de correo | `config/settings.py`, `.env.example`, `docker-compose.yml` | SMTP por variables de entorno; timeout de reset 1 h; backend de consola en desarrollo |
| URLs de recuperación | `config/urls.py` | Rutas `password_reset/*` usando vistas built-in de Django |
| Plantillas | `templates/registration/password_reset_form.html`, `password_reset_done.html`, `password_reset_confirm.html`, `password_reset_complete.html`, `password_reset_email.html`, `password_reset_subject.txt` | Flujo en español, coherente con la UI existente |
| Login | `templates/registration/login.html` (o plantilla actual de login) | Enlace “Olvidé mi clave” |
| Administración de usuarios | `cuentas/admin.py` (y `cuentas/forms.py` si hace falta) | Email obligatorio al crear/editar usuarios |
| Pruebas | `cuentas/tests/` | Solicitud de reset, mensaje genérico, enlace válido/vencido/usado, email obligatorio |
| Docs | `README.md`, `docs/despliegue-servidor-interno.md`, `docs/puesta-en-marcha.md` | Variables SMTP y nota operativa |

### 2. Modelo de datos

- Sin cambio de esquema. `Usuario` ya hereda `email` de `AbstractUser`.
- Se mantiene `email` en DB como permite AbstractUser (compatibilidad con usuarios existentes); la obligatoriedad se enforce en admin/form (RF-49). No se fuerza unicidad en esta enmienda (Django no la exige por defecto; la recuperación usa el correo indicado y el mensaje es genérico).
- Usuarios existentes sin correo: siguen pudiendo iniciar sesión; no podrán recuperar clave hasta que el Administrador cargue su correo (CL-27).

### 3. Lógica de negocio

- Se usa la lógica built-in de Django (`PasswordResetForm`, tokens de `PasswordResetTokenGenerator`, vistas de auth). No se implementa lógica propia de tokens.
- `PASSWORD_RESET_TIMEOUT = 3600` (1 hora, RNF-16).
- `PasswordResetForm` de Django envía solo a usuarios activos con contraseña usable y la vista muestra siempre la misma página de “hecho”, lo que cumple RF-45/RF-46 (sin enumeración).

### 4. Flujo / interfaz

1. Login muestra enlace “¿Olvidaste tu clave?”.
2. Formulario pide correo y muestra mensaje genérico al enviar.
3. Si existe usuario activo con ese correo, Django envía mail con enlace de un solo uso.
4. El enlace abre formulario de nueva clave; al confirmar, redirige a “clave cambiada” y permite iniciar sesión.
5. Enlace inválido/vencido/usado: pantalla de error con opción de solicitar uno nuevo.

### 5. Seguridad, permisos y auditoría

- Recuperación accesible sin sesión (solo esas rutas públicas); el resto sigue protegido.
- No se revela si el correo existe (RF-46).
- Token de un solo uso y vencimiento 1 h (RNF-16, built-in Django).
- No registrar correos, claves ni enlaces en logs (RNF-03, RNF-16).
- SMTP con TLS (STARTTLS) y credenciales por variables de entorno/secretos; nunca en repo.
- CSRF en formularios POST (built-in templates).
- Admin sigue restringido a rol Administrador; email obligatorio al guardar usuario (RF-49).
- Datos personales: correos reales solo en producción; en tests usar `@example.com`.

### 6. Decisiones

- **Django auth views built-in** (elegido) vs. flujo propio. Alternativa descartada: implementar tokens/envío manual (más código y riesgo). Justificación: simplicidad y seguridad probada.
- **Email obligatorio en form/admin, no constraint DB nueva** (elegido) vs. `email` NOT NULL/unique con migración. Alternativa descartada: migración forzada que rompe usuarios existentes sin correo. Justificación: compatibilidad con CL-27 y decisión aprobada.
- **Backend SMTP configurable por env; consola en desarrollo** (elegido) vs. SMTP fijo. Justificación: evita envíos reales en dev/tests y permite cambiar el proveedor SMTP por entorno.
- **SMTP del proveedor anterior** (antecedente histórico, reemplazado por la enmienda 2026-12-16): host anterior, STARTTLS, remitente fijado en la configuración, autenticación sí y clave como secreto. Requiere salida a Internet desde el servidor.

### 7. Configuración (variables nuevas)

- `EMAIL_BACKEND` (default `django.core.mail.backends.console.EmailBackend` en dev; SMTP en prod)
- `EMAIL_HOST` (default `smtp.gmail.com` según enmienda 2026-12-16)
- `EMAIL_PORT` (default `587`)
- `EMAIL_HOST_USER` (default `<REMITENTE_CONFIGURADO>` según enmienda 2026-12-16)
- `EMAIL_HOST_PASSWORD` (secreto, vacío por defecto)
- `EMAIL_USE_TLS` (default `1`)
- `EMAIL_USE_SSL` (default `0`)
- `DEFAULT_FROM_EMAIL` (default `<REMITENTE_CONFIGURADO>` según enmienda 2026-12-16)
- `PASSWORD_RESET_TIMEOUT` fijo en settings a `3600` (no secreto).

### 8. Estrategia de tests

- `cuentas/tests/`: solicitud de reset para usuario activo con email ficticio genera mail (mail.outbox / backend locmem); correo inexistente responde igual y no envía mail; enlace válido permite cambiar clave e iniciar sesión; enlace inválido/vencido/usado es rechazado; usuario sin email no recibe mail.
- `cuentas/tests/`: admin/form rechaza usuario sin email (RF-49).
- Pruebas con emails ficticios (`usuario@example.com`), sin credenciales reales.
- Regresión: login/logout existente sigue pasando.

### 9. Trazabilidad

| Requisito | Tarea |
|-----------|-------|
| RF-47, RF-48, RF-49, RF-50, RNF-16 | T39, T41 |
| RF-51, RF-41 | T40 |
| RNF-17 | T39, T42 |
| CL-24..CL-28, CA-28..CA-31 | T40, T41 |

## 12. Enmienda 2026-12-14: precio de referencia fuera de rango

### 1. Componentes y archivos

| Componente | Archivos | Responsabilidad |
|-----------|----------|-----------------|
| Validación del SIDICO | `catalogo/services.py` | Rechazar precios de referencia fuera de rango durante el parseo, con fila y código de insumo |
| Vista de importación | `catalogo/views.py` | Sin cambios: reutiliza `_detalle_errores` y `_rechazar` para conservar el catálogo y registrar el motivo |
| Pruebas | `catalogo/tests/test_services.py`, `catalogo/tests/test_importacion.py` | Casos unitarios y de vista con datos ficticios |

### 2. Modelo de datos y cambios de esquema

- Sin cambios de esquema: `Insumo.precio_ref` sigue con `max_digits=12, decimal_places=2`.
- No se ejecutan migraciones: la validación ocurre antes de guardar.

### 3. Lógica de negocio en funciones puras

- Constante `PRECIO_REF_MAXIMO = Decimal("9999999999.99")` en `catalogo/services.py`.
- `_normalizar_fila` valida `abs(precio_ref) <= PRECIO_REF_MAXIMO`; si no, lanza `ValueError` con texto que incluye el código de insumo y el límite.
- `parsear_filas` sigue armando `{"fila": numero, "motivo": ...}`; la vista compone el aviso con “fila N: …” y registra el rechazo.

### 4. Algoritmo principal

1. Leer encabezados/filas y validar columnas (existente).
2. Normalizar cada fila; si el precio excede el rango, acumular error con fila y código.
3. Si hay errores, rechazar sin borrar el catálogo anterior y mostrar los primeros errores.
4. Si no hay errores, reemplazar el catálogo en una transacción (existente).

### 5. Interfaz y flujos

- El mensaje de error de la importación y el registro de auditoría contienen la fila y el código del insumo con precio inválido.

### 6. Seguridad, permisos y auditoría

- Sin cambios: la importación sigue restringida al rol Compras y el rechazo queda registrado con usuario, fecha y hora.

### 7. Decisiones con alternativa descartada

- **Validar en el parseo** (elegido) vs. capturar `DataError` de MariaDB al guardar. Alternativa descartada: depende del motor de base y da un mensaje genérico; la validación pura es portable y testeable.
- **Mantener el rango actual** (elegido por la persona responsable) vs. ampliar el campo y migrar. Alternativa descartada: aceptaría precios probablemente erróneos y requeriría cambio de esquema.

### 8. Estrategia de tests

- `test_services.py`: precio mayor y menor que el límite producen error con fila y código; precio en el límite se acepta.
- `test_importacion.py`: archivo `.xlsx` ficticio con precio fuera de rango conserva el catálogo anterior, registra rechazo y muestra fila/código en el detalle.

### 9. Trazabilidad

| Requisito | Tarea |
|-----------|-------|
| RF-38, RF-52, RF-53, CL-29, CA-32 | T43 |

## 13. Enmienda 2026-12-16: remitente y proveedor SMTP configurables

### 1. Componentes y archivos

| Componente | Archivos | Responsabilidad |
|------------|----------|-----------------|
| Configuración de correo | `config/settings.py` | Defaults del SMTP (Gmail) y del remitente como marcador; la dirección real llega por entorno |
| Compose | `docker-compose.yml` | Propagar las variables SMTP al servicio `web` con defaults sin dirección real |
| Plantilla de entorno | `.env.example` | Documentar `EMAIL_HOST`, `EMAIL_HOST_USER` y `DEFAULT_FROM_EMAIL` con marcador, sin credenciales |
| Documentación | `README.md`, `docs/puesta-en-marcha.md`, `docs/despliegue-servidor-interno.md` | Tablas de variables actualizadas y nota sobre contraseña de aplicación de Gmail |
| Pruebas | `cuentas/tests/test_recuperacion_clave.py` | Verificar defaults, override por entorno y que no quede dirección real en el repositorio |
| Registro | `MEMORY.md` | Enmienda aprobada y fase en curso |

### 2. Modelo de datos y cambios de esquema

- Sin cambios de esquema y sin migraciones: solo configuración, documentación y pruebas.
- El correo de cada usuario sigue en `Usuario.email`; el flujo de restablecimiento no se modifica.

### 3. Lógica de negocio en funciones puras

- No se agrega lógica propia: Django construye y envía el mensaje con la configuración vigente.
- Defaults: `EMAIL_HOST=smtp.gmail.com`, `EMAIL_PORT=587`, `EMAIL_USE_TLS=1`, `EMAIL_USE_SSL=0`.
- `EMAIL_HOST_USER` y `DEFAULT_FROM_EMAIL` tienen como default el marcador `<REMITENTE_CONFIGURADO>`; el valor real se entrega solo por variables de entorno.
- `PASSWORD_RESET_TIMEOUT` sigue en `3600` (1 hora, RNF-16).

### 4. Algoritmo principal

1. Al iniciar, Django lee las variables SMTP del entorno; si faltan, usa los defaults de Gmail y el marcador.
2. La persona solicita recuperación desde “Olvidé mi clave” y Django envía el enlace de un solo uso desde la dirección configurada.
3. El enlace define la clave nueva igual que hoy; el remitente no interviene en el token ni en el vencimiento.
4. La verificación de envío real se hace en un entorno controlado con la cuenta ya configurada por la persona responsable.

### 5. Interfaz y flujos

- Sin cambios de pantallas ni de textos: el enlace de recuperación y el mensaje genérico se mantienen.
- Único cambio visible: el correo recibido figura con el remitente configurado en el entorno.

### 6. Seguridad, permisos y auditoría

- La autenticación SMTP usa contraseña de aplicación de Gmail, cargada como secreto en el entorno; no se lee ni se escribe en el repositorio.
- La dirección institucional real no se copia a spec, plan, tareas, tests ni documentación; solo se usa marcador en esos archivos.
- Los logs no registran credenciales ni el contenido del correo; se mantiene el filtro actual.
- En pruebas se usan correos ficticios y el backend de consola/locmem; nunca envíos reales.

### 7. Decisiones con su alternativa descartada

- **SMTP de Gmail (`smtp.gmail.com:587`, STARTTLS)** elegido por el Solicitante frente a conservar el proveedor anterior. Alternativa descartada: el host anterior no corresponde al buzón nuevo y el envío fallaría.
- **Contraseña de aplicación** elegida frente a la contraseña normal de la cuenta: es lo que Gmail exige para SMTP con autenticación y evita exponer la clave principal.
- **Marcador `<REMITENTE_CONFIGURADO>` en spec, plan, tareas y docs** frente a escribir la dirección literal como estaba en RNF-17. Alternativa descartada: publicar un dato institucional en el repositorio.
- **Sin dependencias nuevas**: se reutiliza la configuración SMTP que ya trae Django.

### 8. Estrategia de tests

- Actualizar `cuentas/tests/test_recuperacion_clave.py`: las aserciones que fijaban el remitente anterior pasan a comprobar `smtp.gmail.com`, puerto 587, TLS activo y el marcador como default.
- Probar que un valor de entorno/distinto override el remitente, sin escribir la dirección real en el test (usar `remitente@example.com`).
- Búsqueda de la dirección anterior en los archivos versionados para confirmar que no queda referencia.
- Cierre: `python manage.py test`, `ruff check .`, `python manage.py makemigrations --check` y `check --deploy` con perfil de producción.

### 9. Trazabilidad

| Requisito | Tarea |
|-----------|-------|
| RNF-17 | T44, T45 |
| CA-33 | T45 |

## 14. Enmienda 2026-12-17: encabezado del PDF FG-68

### 1. Componentes y archivos

| Componente | Archivos | Responsabilidad |
|------------|----------|-----------------|
| Generación del PDF | `reportes/pdf.py` | Dibujar la leyenda de Compras en 12 pt en la esquina superior derecha; quitar el bloque de calidad y la leyenda debajo del logo |
| Pruebas | `reportes/tests/test_pdf.py` | Verificar texto, tamaño y posición en el PDF generado al exportar y al guardar |
| Documentación | `docs/decisiones-tecnicas.md`, `docs/puesta-en-marcha.md`, `CHANGELOG.md`, `README.md` (si aplica) | Describir el encabezado vigente sin referencias al bloque eliminado |
| Registro | `MEMORY.md` | Enmienda aprobada y fase en curso |

### 2. Modelo de datos y cambios de esquema

- Sin cambios de esquema y sin migraciones: solo cambia el dibujo del encabezado del PDF.
- Los pedidos guardados no se editan (RF-23): el encabezado nuevo se aplica a todos los PDF generados desde ahora (CA-34).

### 3. Lógica de negocio en funciones puras

- No hay lógica de negocio nueva; los datos del pedido siguen saliendo de `datos_pdf`.
- Se conserva una sola constante para la leyenda (`SISTEMA`) y se eliminan las del bloque de calidad.

### 4. Algoritmo principal

```
_pagina(lienzo, documento):
  dibujar el logo en la esquina superior izquierda
  dibujar "Sistema de Gestión de Compras" con Helvetica 12 alineado a la derecha, en la fila del bloque anterior
  dibujar "Impreso: <fecha y hora>" debajo de la leyenda
  trazar la línea horizontal del encabezado
```

### 5. Interfaz y flujos

- El PDF que se abre al guardar y el que se exporta desde el detalle usan el mismo generador y muestran el encabezado nuevo.
- Debajo del logo queda solo el logo, sin texto nuevo en ese lugar.

### 6. Seguridad, permisos y auditoría

- Sin cambios de permisos ni de auditoría: se mantienen las verificaciones de acceso a detalle y exportación.
- No se agregan datos personales al PDF; se conservan "Impreso" y la numeración de páginas.

### 7. Decisiones con alternativa descartada

| Decisión | Alternativa descartada | Motivo |
|----------|------------------------|--------|
| Trasladar la leyenda al extremo superior derecho con 12 pt | Duplicarla debajo del logo y en el bloque derecho | El Solicitante pidió moverla, no repetirla; 12 pt fija "letras medianas" con un valor verificable |
| Borrar Calidad, FG-68, revisión y fecha de revisión | Conservar FG-68 como referencia del formulario | El Solicitante pidió sacar todo ese bloque |
| Aplicar el cambio a todos los PDF | Aplicarlo solo al PDF que se abre al guardar | El encabezado pertenece al generador compartido y los pedidos guardados no se editan |

### 8. Estrategia de tests

- `reportes/tests/test_pdf.py`: comprobar que la leyenda se dibuja con 12 pt y alineada a la derecha, que no queda debajo del logo y que el PDF no contiene los textos del bloque eliminado; verificarlo en la exportación y en la respuesta de guardado.
- Sin datos reales: solo servicios, usuarios e insumos ficticios que ya usa la suite.

### 9. Trazabilidad

| Requisito | Tarea |
|-----------|-------|
| RF-32, RF-54, RF-55, RF-56, RNF-08, CA-19, CA-34 | T47, T48, T49 |

## 15. Enmienda 2026-12-28: enlace «Manual de uso» y manual con capturas reales

### 1. Componentes y archivos

| Componente | Archivos | Responsabilidad |
|------------|----------|-----------------|
| Pie y menú móvil | `templates/base.html` | Reemplazar «Pedidos de insumos» del lado derecho del pie por el enlace «Manual de uso» al PDF; agregar el mismo enlace al menú de celular |
| Manual en Word | `docs/manual-usuario-pedidos.docx` | Guía para los usuarios con las capturas reales y el texto de los cuatro temas |
| Manual en PDF enlazado | `static/manual/manual-usuario-pedidos.pdf` | Versión PDF servida como archivo estático, destino del enlace «Manual de uso» |
| Copia del PDF junto al Word | `docs/manual-usuario-pedidos.pdf` | Entregable para distribuir o imprimir junto al `.docx` |
| Pruebas | `comun/tests/test_interfaz.py` | Verificar el pie, el destino del enlace y la presencia de los archivos del manual |
| Registro | `MEMORY.md` | Enmienda aprobada y resultado de los checks |

### 2. Modelo de datos y cambios de esquema

- Sin cambios de esquema ni migraciones: solo cambia una plantilla y se suman archivos de documentación y estáticos.

### 3. Lógica de negocio en funciones puras

- No hay lógica de negocio nueva: el enlace usa `{% static %}` y el PDF es un archivo versionado servido por el middleware de estáticos ya configurado.

### 4. Algoritmo principal

```
pie de base.html:
  izquierda: "Hospital Regional Diego Paroissien · Uso interno"
  derecha: <a href="{% static 'manual/manual-usuario-pedidos.pdf' %}" target="_blank">Manual de uso</a>
menú móvil:
  agregar el mismo enlace «Manual de uso»
```

### 5. Interfaz y flujos

- Después de ingresar, el menú lateral y el pie de página se muestran en todas las pantallas autenticadas. En el pie, el texto del extremo derecho pasa de «Pedidos de insumos» a «Manual de uso», que abre el PDF en una pestaña nueva.
- En celular, «Manual de uso» también está dentro del menú desplegable.
- El login no muestra menú ni pie, por lo que no cambia.
- El manual cubre: ingreso y cierre de sesión; alta de pedido (incluidos los avisos de duplicado y la apertura del PDF); consulta, filtros y exportaciones; importación del catálogo SIDICO; y administración de usuarios y claves por el rol Administrador (alta, rol, cambio de clave y desactivación, sin recuperación por correo).
- Las capturas se toman de la aplicación real en un entorno local descartable con datos ficticios (`Servicio Alfa`, `Persona Prueba 01`, `0101 / Guante de examen`, `persona.beta@example.com`), con el logo del hospital en el encabezado. No se usan usuarios, servicios, pedidos ni catálogo de ninguna base con datos institucionales.

### 6. Seguridad, permisos y auditoría

- El PDF se sirve como archivo estático dentro del perímetro de la red interna (RNF-04); contiene únicamente datos ficticios y explicaciones de uso, sin credenciales ni información sensible.
- No se modifican permisos, sesiones ni auditoría: el enlace está en la plantilla base y no agrega vistas ni endpoints nuevos.
- Las capturas del panel de administración muestran solo campos del formulario y datos ficticios, nunca claves en claro ni datos reales de personal.

### 7. Decisiones con alternativa descartada

| Decisión | Alternativa descartada | Motivo |
|----------|------------------------|--------|
| Servir el PDF como archivo estático en `/static/manual/` | Agregar una vista autenticada para descargarlo | Reutiliza WhiteNoise sin código ni dependencias nuevas; el manual no contiene datos sensibles y el sistema ya está limitado a la red interna |
| Conservar `docs/manual-usuario-pedidos.docx` y agregar su PDF | Crear otro archivo con la grafía «manual-susario-pedidos.docx» | Es el archivo del manual ya versionado; la grafía del pedido fue un error de tipeo, no un nombre nuevo |
| Capturas en entorno descartable con datos ficticios | Capturar la base local `pedidos-mudanza` o la de producción | Esa base contiene usuarios y catálogo que parecen reales; la constitución prohíbe datos reales en capturas |
| Incluir en «claves» solo la administración por el rol Administrador | Documentar el flujo de recuperación por correo | El Solicitante pidió «administrar las claves» y el alcance aprobado es alta/cambio de usuarios y contraseñas |

### 8. Estrategia de tests

- `comun/tests/test_interfaz.py`: para cada rol, comprobar que el pie contiene «Manual de uso» apuntando a `/static/manual/manual-usuario-pedidos.pdf` y que ya no muestra `<span>Pedidos de insumos</span>`; comprobar que el enlace está también en el menú móvil y que el PDF enlazado es encontrado por los finders de estáticos y tiene estructura válida. La validación del `.docx` (OOXML con 7 capturas, sin datos reales) se hace fuera del contenedor porque `.dockerignore` excluye `docs/`.
- Cierre: `python manage.py test`, `ruff check .`, `python manage.py makemigrations --check` y `check --deploy` con perfil de producción.

### 9. Trazabilidad

| Requisito | Tarea |
|-----------|-------|
| RF-57, RF-58, RF-59, CL-30, CA-35 | T50, T51, T52 |
