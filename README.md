# Pedidos de insumos

Aplicación web para que los servicios de la institución carguen pedidos de insumos y el área de Compras los reciba, consulte y exporte. Reemplaza la aplicación heredada en Visual FoxPro 6.

- Versión: `1.3` (spec `001-mvp`).
- Stack: Python 3.14, Django 6.1, MariaDB en producción y SQLite en desarrollo.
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

## Roles

| Rol | Alcance |
|-----|---------|
| Administrador | Administra usuarios y servicios desde `/admin/`; consulta la auditoría de la administración. |
| Compras | Importa el catálogo, carga pedidos eligiendo el servicio destinatario y consulta/exporta los pedidos de todos los servicios. |
| Servicio | Carga pedidos y consulta/exporta únicamente los pedidos de su servicio. |

Los usuarios se crean y modifican desde el panel de administración. Un administrador debe estar activo, ser `is_staff` y pertenecer al grupo `Administrador`. El grupo recibe todos los permisos en cada `migrate`.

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

En producción no se usa un archivo `.env` versionado: las variables se definen en el entorno del contenedor o en los secretos de Dokploy.

| Variable | Obligatoria en el contenedor | Valor por defecto | Uso |
|----------|------------------------------|-------------------|-----|
| `DJANGO_SECRET_KEY` | Sí | Solo valor de desarrollo | Clave secreta de Django; en producción debe ser larga y única. |
| `DJANGO_DEBUG` | No | `1` local; `0` en la imagen | Nunca usar `1` en producción. |
| `DJANGO_ALLOWED_HOSTS` | No | `localhost,127.0.0.1` | Hosts permitidos; en producción incluir el host interno. |
| `PEDIDOS_HTTPS` | No | `0` | `1` cuando Dokploy publica con TLS: activa redirección, cookies seguras y HSTS. |
| `PEDIDOS_CSRF_TRUSTED_ORIGINS` | No | Vacío | Orígenes confiables para CSRF cuando hay proxy o TLS. |
| `PEDIDOS_DB_ENGINE` | No | `sqlite` local; `mysql` en la imagen | Motor de base de datos. |
| `PEDIDOS_DB_NAME` | No | `pedidos` | Nombre de la base. |
| `PEDIDOS_DB_USER` | No | `pedidos` | Usuario de la base. |
| `PEDIDOS_DB_PASSWORD` | Sí | Sin valor | Clave de la base; solo letras, números y `._~!@#%^&*()+=:-`. |
| `PEDIDOS_DB_HOST` | No | `127.0.0.1` | Host de MariaDB. |
| `PEDIDOS_DB_PORT` | No | `3306` | Puerto de MariaDB. |

No leer, copiar ni versionar claves reales. La configuración de esta aplicación se define por variables de entorno; no usar el `.env` heredado de la aplicación anterior.

## Docker

La imagen incluye MariaDB, Gunicorn y `cron` en un único contenedor. El arranque inicializa la base, crea el usuario, aplica las migraciones, programa el respaldo y ejecuta la aplicación como el usuario sin privilegios `pedidos`.

```sh
docker build -t pedidos:latest .
```

```sh
docker run -d --name pedidos \
  -p 8000:8000 \
  -v pedidos_datos:/var/lib/mysql \
  -v pedidos_respaldos:/respaldos \
  -e DJANGO_SECRET_KEY="CAMBIAR_CLAVE_LARGA_Y_UNICA" \
  -e PEDIDOS_DB_PASSWORD="CAMBIAR_CLAVE_DE_LA_BASE" \
  -e DJANGO_ALLOWED_HOSTS="pedidos.interno" \
  -e PEDIDOS_HTTPS=0 \
  pedidos:latest
```

Reemplazar los valores de ejemplo. Con TLS, usar `PEDIDOS_HTTPS=1` y definir `PEDIDOS_CSRF_TRUSTED_ORIGINS` si el proxy lo requiere.

- Los datos quedan en el volumen `pedidos_datos` (`/var/lib/mysql`).
- Los respaldos quedan en el volumen `pedidos_respaldos` (`/respaldos`).
- `docker logs -f pedidos` muestra el registro de la aplicación.
- El contenedor tiene un healthcheck contra `/login`.

En Dokploy, crear un servicio con este `Dockerfile`, montar ambos volúmenes y definir las variables y secretos. No exponer el servicio fuera de la red interna. El checklist completo está en [`docs/puesta-en-marcha.md`](docs/puesta-en-marcha.md) y el paso a paso para un servidor interno en [`docs/despliegue-servidor-interno.md`](docs/despliegue-servidor-interno.md).

### Primer administrador en el contenedor

```sh
docker exec -u pedidos -it pedidos python manage.py createsuperuser
docker exec -u pedidos -it pedidos python manage.py shell -c "from django.contrib.auth.models import Group; from cuentas.models import Usuario; u = Usuario.objects.get(username='USUARIO'); u.groups.add(Group.objects.get(name='Administrador'))"
```

Reemplazar `USUARIO`. Luego ingresar a `/admin/` para crear servicios y usuarios.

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

Usar una clave de prueba, no la de producción. El perfil de producción exige `PEDIDOS_HTTPS=1` para que `check --deploy` quede sin observaciones.

## Respaldo

- Se ejecuta todos los días a las **03:00** de `America/Argentina/Buenos_Aires`.
- Lo programa `cron` dentro del contenedor.
- Genera `/respaldos/pedidos-AAAA-MM-DD.sql.gz`.
- Conserva el respaldo del día y los 6 anteriores (retención de 7 días).
- El registro queda en `/var/log/pedidos-respaldo.log`.
- Solo se respalda la base: la aplicación no guarda archivos subidos; el Excel del SIDICO se procesa en memoria.

Ejecutar un respaldo manual:

```sh
docker exec pedidos /app/scripts/respaldo.sh
```

Verificar:

```sh
docker exec pedidos ls -lh /respaldos
docker exec pedidos tail -n 20 /var/log/pedidos-respaldo.log
docker exec pedidos sh -c 'gzip -t /respaldos/pedidos-$(date +%F).sql.gz && echo "respaldo válido"'
```

Los respaldos contienen datos institucionales y de usuarios. Guardarlos en un volumen con acceso restringido y no copiarlos a ubicaciones públicas.

## Restauración

Procedimiento resumido; el detalle está en [`docs/respaldo-restauracion.md`](docs/respaldo-restauracion.md).

1. Avisar a las personas usuarias y detener el contenedor:

   ```sh
   docker stop pedidos
   ```

2. Abrir un contenedor temporal con los mismos volúmenes, sin el arranque normal:

   ```sh
   docker run --rm -it --name pedidos-restauracion \
     -v pedidos_datos:/var/lib/mysql \
     -v pedidos_respaldos:/respaldos \
     --entrypoint sh pedidos:latest
   ```

   Usar los nombres reales de los volúmenes configurados en Dokploy.

3. Dentro del contenedor temporal, iniciar MariaDB y restaurar:

   ```sh
   mysqld_safe --user=mysql --datadir=/var/lib/mysql --bind-address=127.0.0.1 &
   until mysqladmin ping --silent; do sleep 1; done
   gunzip -c /respaldos/pedidos-AAAA-MM-DD.sql.gz | mysql -uroot pedidos
   mysqladmin -uroot shutdown
   exit
   ```

   Si la base no existiera en el volumen:

   ```sh
   mysql -uroot -e "CREATE DATABASE pedidos CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
   ```

4. Iniciar el contenedor normal y verificar:

   ```sh
   docker start pedidos
   docker exec pedidos python manage.py showmigrations --plan | tail
   ```

   Ingresar al sistema, consultar los pedidos recientes y comprobar que el catálogo y los usuarios estén disponibles.

## Logs, errores y auditoría

- Los registros de la aplicación salen por la consola del contenedor (`docker logs`).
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
