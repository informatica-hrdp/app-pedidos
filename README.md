# Pedidos de insumos

Aplicación web para que los servicios de la institución carguen pedidos de insumos y el área de Compras los reciba, consulte y exporte. Reemplaza la aplicación heredada en Visual FoxPro 6.

- Versión: `1.5` (spec `001-mvp`).
- Stack: Python 3.14, Django 6.1, MariaDB en producción con Docker Compose y SQLite en desarrollo.
- Servicios: `web` (Django + Gunicorn) y `db` (MariaDB) separados; Dokploy para el despliegue.
- Interfaz: Tailwind CSS compilado y versionado; producción no necesita Node.
- Acceso: solo desde la red interna de la institución.

## Alcance

- El pedido pertenece al **servicio**, no a la persona que lo carga.
- Los pedidos son inmutables: no se editan ni se eliminan y no tienen estado.
- Obligatorios: servicio, necesidad y al menos un insumo con cantidad mayor que cero.
- "Solicita" y "Observación" son opcionales.
- Si hay un pedido del mismo servicio con los mismos insumos y cantidades dentro de las últimas 48 horas, el sistema avisa y la persona decide si lo guarda.
- El catálogo SIDICO lo importa únicamente Compras desde un archivo `.xlsx` o `.xls` de hasta 20 MB; el reemplazo es total y atómico. Un archivo inválido conserva el catálogo anterior.
- Exportaciones: Excel con el modelo de cotización y PDF con el formato institucional FG-68.
- Al guardar un pedido, su PDF se abre en una ventana nueva para descargarlo o imprimirlo; la pestaña de carga queda vacía con el aviso "Pedido guardado", lista para cargar otro pedido.
- Recuperación de clave por correo: el usuario solicita un enlace de restablecimiento (válido por 1 hora). El correo del usuario es obligatorio.

## Roles

| Rol | Alcance |
|-----|---------|
| Administrador | Administra usuarios y servicios desde `/admin/`; consulta la auditoría de la administración. |
| Compras | Importa el catálogo, carga pedidos eligiendo el servicio destinatario y consulta/exporta los pedidos de todos los servicios. |
| Servicio | Carga pedidos y consulta/exporta únicamente los pedidos de su servicio. |

Los usuarios se crean y modifican desde el panel de administración. Cada usuario debe tener correo electrónico (obligatorio, se usa para recuperar la clave). Un administrador debe estar activo, ser `is_staff` y pertenecer al grupo `Administrador`. El grupo recibe todos los permisos en cada `migrate`.

## Arranque local

Requisitos: Python 3.14 y, solo si se recompila el CSS, Node.js.

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

Abrir `http://127.0.0.1:8000/`.

En desarrollo se usa SQLite (`db.sqlite3`, ignorado por git) y no hace falta configurar la base. Para usar MariaDB local, definir las variables `PEDIDOS_DB_*` y `PEDIDOS_DB_ENGINE=mysql`.

Para que el superusuario inicial pueda entrar al panel, agregarlo al grupo `Administrador`:

```sh
python manage.py shell -c "from django.contrib.auth.models import Group; from cuentas.models import Usuario; u = Usuario.objects.get(username='USUARIO'); u.groups.add(Group.objects.get(name='Administrador'))"
```

Reemplazar `USUARIO` por el nombre creado. Después, desde `/admin/`, crear los servicios y las personas de Compras y Servicio, asignarles su servicio y su grupo.

### CSS

`static/css/app.css` está versionado y es el que se sirve en producción. Solo se recompila si se cambian las plantillas, el JavaScript o `static/css/entrada.css`:

```sh
npm ci
npm run css:build
```

Para desarrollo con recarga automática: `npm run css:watch`.

## Variables de entorno

En producción no se versiona un archivo `.env`: las variables se cargan en el entorno de Compose o en los secretos de Dokploy. El `.env` local sirve para interpolación y desarrollo; está ignorado por git.

| Variable | Obligatoria | Valor por defecto | Uso |
|----------|-------------|-------------------|-----|
| `DJANGO_SECRET_KEY` | Sí | Solo valor de desarrollo | Clave secreta de Django; en producción debe ser larga y única. |
| `DJANGO_DEBUG` | No | `1` local; `0` en Compose | Nunca usar `1` en producción. |
| `DJANGO_ALLOWED_HOSTS` | No | `localhost,127.0.0.1` | Hosts permitidos; en producción incluir el host interno. |
| `PEDIDOS_HTTPS` | No | `0` | `1` cuando Dokploy publica con TLS: activa redirección, cookies seguras y HSTS. |
| `PEDIDOS_CSRF_TRUSTED_ORIGINS` | No | Vacío | Orígenes confiables para CSRF cuando hay proxy o TLS. |
| `PEDIDOS_CONFIAR_PROXY` | No | `0` | `1` detrás del proxy inverso interno de Dokploy: audita la IP de origen y aplica el bloqueo por esa IP. No activar si `web` queda accesible directo. |
| `PEDIDOS_DB_ENGINE` | No | `sqlite` local; `mysql` en Compose | Motor de base de datos. |
| `PEDIDOS_DB_NAME` | No | `pedidos` | Nombre de la base. |
| `PEDIDOS_DB_USER` | No | `pedidos` | Usuario de la base. |
| `PEDIDOS_DB_PASSWORD` | Sí | Sin valor | Clave de la base; solo letras, números y `._~!@#%^&*()+=:-`. |
| `PEDIDOS_DB_ROOT_PASSWORD` | Sí en Compose | Sin valor | Clave de root de MariaDB; solo se usa al inicializar y al restaurar. |
| `PEDIDOS_DB_HOST` | No | `127.0.0.1` local; `db` en Compose | Host de MariaDB. |
| `PEDIDOS_DB_PORT` | No | `3306` | Puerto de MariaDB. |
| `PEDIDOS_PUERTO` | No | `8000` | Puerto del host que publica el servicio `web`. |
| `PEDIDOS_RESPALDOS_DIR` | No | `respaldos/` | Carpeta del host donde se guardan los respaldos. |
| `PEDIDOS_RETENCION_DIAS` | No | `7` | Días de respaldos que se conservan. |
| `EMAIL_BACKEND` | No | Consola en desarrollo; SMTP en Compose | Backend de correo. En producción usar `django.core.mail.backends.smtp.EmailBackend`. |
| `EMAIL_HOST` | No | `smtp.gmail.com` | Servidor SMTP para recuperación de clave. |
| `EMAIL_PORT` | No | `587` | Puerto SMTP. |
| `EMAIL_HOST_USER` | No | `<REMITENTE_CONFIGURADO>` | Usuario SMTP; cargar la dirección del buzón en el entorno. |
| `EMAIL_HOST_PASSWORD` | Sí (si se usa recuperación) | Vacío | Contraseña de aplicación de Gmail. Cargar como secreto; no versionar. |
| `EMAIL_USE_TLS` | No | `1` | TLS (STARTTLS) para SMTP. |
| `EMAIL_USE_SSL` | No | `0` | SSL para SMTP (alternativa a TLS). |
| `DEFAULT_FROM_EMAIL` | No | `<REMITENTE_CONFIGURADO>` | Remitente de los correos; cargar la dirección del buzón en el entorno. |

No leer, copiar ni versionar claves reales. La configuración de esta aplicación se define por variables de entorno; no usar el `.env` heredado de la aplicación anterior.

## Docker Compose

La aplicación corre con dos servicios separados:

- `web`: Django + Gunicorn, con healthcheck contra `/login`.
- `db`: MariaDB oficial, con volumen persistente y healthcheck. No publica el puerto 3306.

El arranque de `web` espera a que `db` esté saludable, aplica las migraciones y ejecuta Gunicorn como el usuario sin privilegios `pedidos`.

1. Copiar las variables y completar los secretos:

   ```sh
   cp .env.example .env
   ```

   Editar `DJANGO_SECRET_KEY`, `PEDIDOS_DB_PASSWORD` y `PEDIDOS_DB_ROOT_PASSWORD`. No versionar el `.env`.

2. Construir y levantar:

   ```sh
   docker compose up -d --build
   docker compose ps
   ```

3. Verificar:

   ```sh
   curl -I http://127.0.0.1:8000/login
   docker compose logs -f web
   ```

- Los datos quedan en el volumen `pedidos_datos_mariadb`.
- Los respaldos quedan en la carpeta `respaldos/` del host, no en un volumen del contenedor.
- `docker compose down` detiene los servicios sin borrar el volumen. **No usar `down -v` con datos reales.**
- Para cambiar el puerto local: `PEDIDOS_PUERTO=8001 docker compose up -d`.
- En Dokploy, desplegar como **Compose** usando `docker-compose.yml`, no como un `Dockerfile` suelto.
- Detrás del proxy inverso interno de Dokploy, cargar `PEDIDOS_CONFIAR_PROXY=1`; si el servicio `web` se publica directo, dejarlo en `0`.

### Primer administrador en Compose

```sh
docker compose exec -u pedidos web python manage.py createsuperuser
docker compose exec -u pedidos web python manage.py shell -c "from django.contrib.auth.models import Group; from cuentas.models import Usuario; u = Usuario.objects.get(username='USUARIO'); u.groups.add(Group.objects.get(name='Administrador'))"
```

Reemplazar `USUARIO`. Luego ingresar a `/admin/` para crear servicios y usuarios.

### Acceso y sesión

- La sesión dura **8 horas** desde el inicio; después se cierra aunque la persona siga usando el sistema.
- **10 intentos fallidos desde una misma IP en 15 minutos** bloquean esa IP durante 15 minutos. El intento bloqueado responde 429 y no se registra como un fallo nuevo.
- Un ingreso exitoso reinicia el conteo de fallos de esa IP.
- Con el proxy inverso interno de Dokploy, definir `PEDIDOS_CONFIAR_PROXY=1` para auditar la IP real del cliente. No activarlo si el puerto de `web` está expuesto directamente.

## Verificación

```sh
python manage.py test
ruff check .
python manage.py makemigrations --check
```

Para el perfil de producción:

```sh
DJANGO_DEBUG=0 PEDIDOS_HTTPS=1 DJANGO_SECRET_KEY="clave-de-prueba-larga" python manage.py check --deploy
```

En PowerShell:

```powershell
$env:DJANGO_DEBUG="0"; $env:PEDIDOS_HTTPS="1"; $env:DJANGO_SECRET_KEY="clave-de-prueba-larga"; python manage.py check --deploy
```

Usar una clave de prueba, no la de producción. El perfil de producción exige `PEDIDOS_HTTPS=1` para que `check --deploy` quede sin observaciones. El despliegue interno sin TLS usa `PEDIDOS_HTTPS=0` y acepta las advertencias W004, W008, W012 y W016.

## Respaldo

- Se ejecuta todos los días a las **03:00** de `America/Argentina/Buenos_Aires`.
- Lo programa el **cron del host**, no el contenedor: `bash scripts/respaldo-host.sh`.
- Genera `respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz`.
- Conserva el respaldo del día y los 6 anteriores (retención de 7 días).
- La copia fuera del servidor la administra Dokploy a partir de los archivos `.sql.gz` ya verificados; el respaldo local del host se mantiene.
- Solo se respalda la base: la aplicación no guarda archivos subidos; el Excel del SIDICO se procesa en memoria.
- El volcado se comprime y verifica antes de reemplazar al archivo definitivo. Si la base no responde, no se guarda un respaldo incompleto.

Ejecutar un respaldo manual:

```sh
bash scripts/respaldo-host.sh
```

Verificar:

```sh
ls -lh respaldos
gzip -t respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz && echo "respaldo válido"
```

Ejemplo de cron en el servidor:

```cron
0 3 * * * cd /ruta/a/pedidos && /usr/bin/bash scripts/respaldo-host.sh >> /var/log/pedidos-respaldo.log 2>&1
```

Los respaldos contienen datos institucionales y de usuarios. La carpeta se crea con permisos restringidos; no copiarla a ubicaciones públicas ni incluirla en la imagen Docker.

## Restauración

Procedimiento resumido; el detalle y la prueba en base descartable están en [`docs/respaldo-restauracion.md`](docs/respaldo-restauracion.md).

> La restauración sobre la base real es destructiva. Avisar a las personas usuarias, hacer un respaldo previo si la base responde y probar el archivo en una base descartable antes de tocar `pedidos`.

1. Detener el servicio web:

   ```sh
   docker compose stop web
   ```

2. Restaurar sobre la base real con el usuario root de MariaDB:

   ```sh
   docker compose exec -T db sh -c \
     'MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb --user=root \
       -e "DROP DATABASE pedidos; \
           CREATE DATABASE pedidos CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"'

   gunzip -c respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz | \
     docker compose exec -T db sh -c \
       'MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb --user=root pedidos'
   ```

3. Iniciar el servicio web y verificar:

   ```sh
   docker compose start web
   docker compose logs --tail=30 web
   docker compose exec -T web python manage.py migrate --check
   ```

   Ingresar al sistema, consultar los pedidos recientes y comprobar que el catálogo y los usuarios estén disponibles.

## Logs, errores y auditoría

- Los registros de la aplicación salen por la consola del servicio `web` (`docker compose logs -f web`).
- El filtro de logs elimina la query string y las trazas para no exponer datos personales ni detalles internos.
- Un error no controlado muestra la plantilla genérica `templates/500.html`, sin rutas, excepciones ni trazas.
- Los inicios de sesión exitosos y fallidos, las importaciones de catálogo y los cambios de usuarios quedan registrados en la base; los cambios de administración se consultan en el historial de `/admin/`.
- El pedido no registra a la persona que lo cargó: se identifica por servicio, fecha y hora.

## Privacidad

- No usar datos reales de personas ni información sensible de la institución en pruebas, fixtures, capturas ni ejemplos.
- Las pruebas usan únicamente datos ficticios.
- No versionar credenciales, claves ni el `.env` heredado.
- La aplicación no trata datos de salud.

## Documentación

- [`specs/001-mvp/spec.md`](specs/001-mvp/spec.md): requisitos.
- [`specs/001-mvp/plan.md`](specs/001-mvp/plan.md): arquitectura y flujos.
- [`specs/001-mvp/tasks.md`](specs/001-mvp/tasks.md): tareas y trazabilidad.
- [`docs/decisiones-tecnicas.md`](docs/decisiones-tecnicas.md): decisiones y alternativas.
- [`docs/respaldo-restauracion.md`](docs/respaldo-restauracion.md): respaldo y restauración detallados.
- [`docs/puesta-en-marcha.md`](docs/puesta-en-marcha.md): checklist de despliegue, datos iniciales y aceptación.
