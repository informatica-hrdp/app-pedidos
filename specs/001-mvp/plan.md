# Plan 001 — MVP: Pedidos de insumos por servicio

Spec: `specs/001-mvp/spec.md` (42 RF, 12 RNF)
Stack: Python + Django + MariaDB, Docker Compose con `web` y `db` separados, Dokploy
Estado: borrador para revisión crítica

## 1. Componentes y archivos

| Componente | Archivos | Responsabilidad |
|-----------|----------|-----------------|
| Configuración | `config/settings.py`, `config/urls.py`, `config/wsgi.py`, `manage.py` | Settings por variables de entorno, ruteo raíz, punto de entrada |
| Cuentas | `cuentas/models.py`, `cuentas/views.py`, `cuentas/signals.py`, `cuentas/admin.py`, `cuentas/tests/` | Usuario con servicio, login/logout, registro de accesos, grupos y admin |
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
| `RegistroAcceso` | `usuario` (nullable), `usuario_intentado`, `resultado`, `fecha_hora`, `ip` | Auditoría de login (RNF-09) |
| `ImportacionCatalogo` | `usuario`, `fecha_hora`, `archivo`, `filas`, `resultado`, `detalle` | Auditoría de importaciones (RNF-09, RNF-12) |

- `Necesidad` es `TextChoices` con los seis valores y prefijo numérico para mostrar ("1. Prioridad Baja"…).
- `Pedido.firma` guarda el hash del contenido normalizado para detectar duplicados sin recorrer todos los pedidos.
- Sin migración de datos: la base arranca vacía (decisión de Etapa 3).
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

Todas se prueban sin base de datos ni servidor.

## 4. Algoritmo principal (pseudocódigo)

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
8. **Auditoría:** `RegistroAcceso` en `user_logged_in` y `user_login_failed`; `ImportacionCatalogo` en cada importación; `LogEntry` del admin para altas y cambios de usuario.
9. **Logs y errores:** logger sin datos personales; plantilla `500.html` genérica; nunca se devuelve `str(e)` al usuario.
10. **Dependencias:** solo las aprobadas en este plan.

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

## 10. Riesgos y puntos a resolver antes de las tareas

1. **Dependencias:** `gunicorn` y `whitenoise` aprobadas el 2026-11-03. Cualquier otra requiere aprobación.
2. **PyMySQL** frente a `mysqlclient`: se acepta PyMySQL por Windows; si aparece un problema de compatibilidad, se cambia a `mysqlclient` con aprobación.
3. **Respaldo sin verificación automática:** se revisa la carpeta a mano y no hay aviso si falla. Riesgo aceptado por el Solicitante; el procedimiento de restauración queda documentado y se prueba una vez antes de la puesta en marcha.
4. **Base separada con volumen:** el volumen de `db` debe sobrevivir a `docker compose down`; nunca se usa `down -v` sobre datos reales y una actualización de imagen se prueba antes de tocar el servidor.
5. **Tailwind compilado:** requiere un paso de compilación en desarrollo; se versiona el CSS resultante.
6. **Listado de usuarios inicial:** no está disponible; se cargan a mano por el admin.
7. **Observación por insumo concatenada:** la descripción guardada queda como copia del momento de la carga; no se actualiza si cambia el catálogo.
