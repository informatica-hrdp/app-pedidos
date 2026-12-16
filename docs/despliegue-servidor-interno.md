# Despliegue en servidor interno con Dokploy

Guía para pasar la aplicación de la máquina del Responsable técnico a un servidor interno. Supone servidor accesible por red interna o VPN, Docker y Dokploy ya instalados, y un repositorio Git privado accesible desde el servidor.

La aplicación se despliega con **Docker Compose** y dos servicios: `web` (Django + Gunicorn) y `db` (MariaDB oficial). La base no se publica a la red.

El agente no ejecuta el despliegue, no hace push y no toca el servidor. Los pasos marcados **[humano]** los ejecuta una persona.

El ingreso es local de Django con los grupos actuales: no se usa SSO ni integración con Active Directory.

## 0. Antes de empezar

- La máquina de desarrollo solo tiene datos de prueba. No se migran al servidor.
- El catálogo real se reimporta desde SIDICO y los usuarios y servicios se crean en el servidor.
- Si en el futuro hay que llevar datos, se hace con volcado y restauración de la base, no copiando archivos.

## 1. Cierre local

Ejecutar desde el repositorio:

```sh
python manage.py test
ruff check .
python manage.py makemigrations --check --dry-run
```

Con perfil de producción (clave larga y distinta de la de desarrollo):

```sh
DJANGO_DEBUG=0 PEDIDOS_HTTPS=1 \
DJANGO_SECRET_KEY="<clave-larga>" \
DJANGO_ALLOWED_HOSTS="pedidos.interno,localhost,127.0.0.1" \
python manage.py check --deploy
```

Resultado esperado: tests en verde, sin cambios de migraciones y `check --deploy` sin advertencias.

Este check usa el perfil con TLS. El despliegue interno definido el 2026-11-12 usa `PEDIDOS_HTTPS=0` y, por lo tanto, `check --deploy` informa las advertencias W004, W008, W012 y W016; son consecuencia aceptada de no cifrar el transporte.

Crear el tag de la versión:

```sh
git tag -a v1.5.0 -m "Versión 1.5.0"
```

## 2. Publicar el repositorio **[humano]**

Dokploy necesita clonar el proyecto desde el servidor.

1. Crear un repositorio **privado** en el Git interno (o GitHub/GitLab privado).
2. Agregar el remoto y subir la rama y los tags:

   ```sh
   git remote add origin <URL_DEL_REPOSITORIO>
   git push -u origin master --tags
   ```

3. En Dokploy, cargar la credencial del Git: deploy key SSH o token de acceso.
4. Verificar desde el servidor que el clonado funciona:

   ```sh
   git clone <URL_DEL_REPOSITORIO> /tmp/pedidos-clon
   rm -rf /tmp/pedidos-clon
   ```

Si el clonado falla, no seguir: es el problema más frecuente (credencial, firewall o URL).

## 3. Crear la aplicación en Dokploy **[humano]**

| Campo | Valor |
|-------|-------|
| Proveedor | Git |
| Tipo | **Docker Compose** |
| Repositorio y rama | El repositorio privado, rama `master` |
| Archivo Compose | `./docker-compose.yml` |
| Puerto interno | `8000` (servicio `web`) |
| Healthcheck | `/login` en el puerto `8000` |
| Réplicas de `web` | `1` por ahora |
| Política de reinicio | `unless-stopped` (definida en Compose) |

### Volúmenes

| Recurso | Uso |
|---------|-----|
| Volumen `pedidos_datos_mariadb` → `/var/lib/mysql` | Base MariaDB persistente; lo administra Compose |
| Carpeta `respaldos/` del host | Respaldos diarios comprimidos |

- No montar nada sobre `/app`.
- No borrar ni recrear el volumen durante una actualización.
- No ejecutar `docker compose down -v` con datos reales.
- El servicio `db` no publica el puerto 3306; solo es accesible desde la red interna de Compose.

### Red

- Publicar **solo** en la red interna o VPN. No exponer el puerto a Internet.
- Si Dokploy exige un dominio, usar un nombre interno (`pedidos.interno`) resuelto por DNS interno.
- Decisión del 2026-11-12: se despliega **sin TLS**, solo en red interna/VPN y sin exposición a Internet. Las credenciales y las cookies viajan sin cifrar; el riesgo queda aceptado y registrado en la sección 12. Si cambia la exposición, habilitar TLS en Dokploy y usar `PEDIDOS_HTTPS=1`.

## 4. Variables de entorno **[humano]**

| Variable | Valor |
|----------|-------|
| `DJANGO_SECRET_KEY` | Clave larga y aleatoria, guardada como secreto |
| `PEDIDOS_DB_PASSWORD` | Clave nueva del usuario de la base; solo `A-Za-z0-9._~!@#%^&*()+=:-` |
| `PEDIDOS_DB_ROOT_PASSWORD` | Clave nueva de root de MariaDB; solo para inicializar y restaurar |
| `DJANGO_ALLOWED_HOSTS` | `pedidos.interno,<IP_DEL_SERVIDOR>,localhost,127.0.0.1` |
| `DJANGO_DEBUG` | `0` |
| `PEDIDOS_HTTPS` | `0` sin TLS; `1` con TLS |
| `PEDIDOS_CSRF_TRUSTED_ORIGINS` | Vacío sin TLS; `https://pedidos.interno` con TLS |
| `PEDIDOS_CONFIAR_PROXY` | `1` detrás del proxy inverso interno de Dokploy; `0` si `web` se publica directo |
| `PEDIDOS_DB_ENGINE` | `mysql` (el servicio `web` ya lo define) |
| `PEDIDOS_DB_NAME` | `pedidos` |
| `PEDIDOS_DB_USER` | `pedidos` |
| `PEDIDOS_DB_HOST` | `db` (el servicio `web` ya lo define) |
| `PEDIDOS_DB_PORT` | `3306` |
| `PEDIDOS_PUERTO` | `8000` |
| `EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST` | `smtp.gmail.com` |
| `EMAIL_PORT` | `587` |
| `EMAIL_HOST_USER` | `<REMITENTE_CONFIGURADO>`: cargar la dirección del buzón |
| `EMAIL_HOST_PASSWORD` | Contraseña de aplicación de Gmail (secreto en Dokploy; no versionar) |
| `EMAIL_USE_TLS` | `1` |
| `EMAIL_USE_SSL` | `0` |
| `DEFAULT_FROM_EMAIL` | `<REMITENTE_CONFIGURADO>`: cargar la dirección del buzón |

Generar cada clave por separado:

```sh
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

No reutilizar las claves de desarrollo ni guardarlas en el repositorio. Si una clave se filtra, rotarla en Dokploy, redesplegar y volver a crear los usuarios si corresponde.

Para la recuperación de clave, el servidor necesita salida a Internet hacia `smtp.gmail.com:587` (STARTTLS). Cargar la dirección del buzón en `EMAIL_HOST_USER` y `DEFAULT_FROM_EMAIL`, y su contraseña de aplicación en `EMAIL_HOST_PASSWORD` como secreto (no versionar).

## 5. Primer despliegue **[humano]**

1. Desplegar y seguir los logs. El primer arranque tarda por la inicialización de MariaDB.
2. Confirmar en los logs:
   - `db` inicializada y healthy;
   - `web` esperando la base;
   - migraciones aplicadas;
   - Gunicorn escuchando en `0.0.0.0:8000`.
3. Verificar los healthchecks de `db` y `web`.
4. Probar desde otra máquina de la red o VPN:

   ```sh
   curl -I http://pedidos.interno:8000/login
   ```

   Debe responder `200` y servirse `/static/css/app.css`.

## 6. Administración inicial **[humano]**

Desde la terminal de Dokploy o desde el host:

```sh
docker compose exec -u pedidos web python manage.py createsuperuser
docker compose exec -u pedidos web python manage.py shell -c "from django.contrib.auth.models import Group; from cuentas.models import Usuario; u = Usuario.objects.get(username='USUARIO'); u.groups.add(Group.objects.get(name='Administrador'))"
```

Después, desde `/admin/`:

1. Crear los servicios.
2. Crear los usuarios con su servicio asignado y su correo electrónico (obligatorio).
3. Asignar los grupos `Administrador`, `Compras` o `Servicio`.
4. Verificar que cada usuario tenga un solo servicio y un correo válido.
5. Importar el catálogo SIDICO desde `/catalogo/importar` con un usuario de Compras.

No crear usuarios con las claves de prueba de la máquina de desarrollo.

## 7. Verificación funcional

Completar el checklist de [`puesta-en-marcha.md`](puesta-en-marcha.md), sección 7. Además:

- [ ] Acceso desde una máquina de la red o VPN, no solo desde el servidor.
- [ ] Un usuario de Servicio no puede ver pedidos de otro servicio.
- [ ] Un usuario de Compras consulta todos los servicios e importa el catálogo.
- [ ] Un administrador cambia el servicio de un usuario desde `/admin/`.
- [ ] Reiniciar `web` no pierde datos.
- [ ] La auditoría registra la IP de origen del cliente y no la del proxy.
- [ ] Diez fallos de ingreso desde una IP bloquean los intentos siguientes durante 15 minutos.
- [ ] Una sesión de prueba se cierra a las 8 horas de su inicio.

## 8. Respaldo y restauración

El respaldo local corre en el **host** a las 03:00 y conserva 7 días. No depende del `cron` del contenedor. La **copia fuera del servidor la administra Dokploy** a partir de los archivos `.sql.gz` ya verificados; el host sigue siendo el origen del respaldo local.

```sh
bash scripts/respaldo-host.sh
ls -lh respaldos
gzip -t respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz && echo "respaldo válido"
```

Programar el cron del host:

```cron
0 3 * * * cd /ruta/a/pedidos && /usr/bin/bash scripts/respaldo-host.sh >> /var/log/pedidos-respaldo.log 2>&1
```

Si `docker compose` no lee el `.env` del proyecto, definir `PEDIDOS_COMPOSE_ENV_FILE` con la ruta del archivo de entorno.

La copia externa de Dokploy debe tomar los `.sql.gz` locales ya verificados, no el volumen de MariaDB en caliente. Definir en Dokploy la frecuencia, la retención y el acceso a la carpeta `respaldos/` o al almacenamiento intermedio que se configure.

- [ ] Respaldo manual válido.
- [ ] Tarea de cron del host programada y respaldo del día siguiente presente.
- [ ] Copia externa configurada en Dokploy desde los `.sql.gz` verificados, con retención definida.
- [ ] Restauración probada desde la copia externa en un entorno controlado, nunca sobre producción.

El procedimiento de restauración está en [`respaldo-restauracion.md`](respaldo-restauracion.md).

## 9. Actualizaciones

1. Ejecutar los checks locales y crear el tag nuevo.
2. Subir el tag y la rama (`git push --tags`).
3. En Dokploy, redesplegar el servicio Compose.
4. El arranque de `web` aplica las migraciones pendientes.
5. Verificar healthchecks, `/login` y un flujo de alta de pedido.
6. No borrar el volumen `pedidos_datos_mariadb`.

Antes de actualizar, hacer un respaldo manual.

## 10. Rollback

1. Conservar la imagen y el tag anterior.
2. Si falla una migración o hay datos inconsistentes, detener `web`, restaurar el último respaldo válido y volver al tag anterior.
3. Verificar `/login`, consulta de pedidos y catálogo.
4. Registrar qué se hizo, cuándo y quién lo autorizó.

## 11. Problemas comunes

| Síntoma | Causa probable | Solución |
|---------|----------------|----------|
| Dokploy no clona | Credencial, URL o firewall | Probar el clonado desde el servidor |
| `db` no queda healthy | Volumen con permisos incorrectos o inicialización lenta | Revisar logs de `db` y esperar el período de gracia |
| `web` reinicia en bucle | `db` no está healthy o falta una variable obligatoria | Revisar `docker compose logs web` y las variables |
| `DisallowedHost` | Falta el host o la IP en `DJANGO_ALLOWED_HOSTS` | Agregar el nombre interno y la IP |
| `CSRF verification failed` con TLS | Falta origen confiable | `PEDIDOS_HTTPS=1` y `PEDIDOS_CSRF_TRUSTED_ORIGINS=https://...` |
| Error de acceso a la base | Caracteres inválidos en `PEDIDOS_DB_PASSWORD` | Usar solo los caracteres permitidos |
| La IP auditada es la del proxy | `PEDIDOS_CONFIAR_PROXY=0` detrás del proxy interno | Poner `PEDIDOS_CONFIAR_PROXY=1` solo si `web` no está expuesto directo |
| 502 desde el proxy | Gunicorn no escucha o puerto mal configurado | Verificar puerto `8000` y logs de `web` |
| Estáticos sin estilos | `collectstatic` falló en el build | Reconstruir la imagen y revisar el build |
| Respaldo con permisos denegados | Carpeta `respaldos/` con dueño o permisos incorrectos | Revisar permisos del host y ejecutar el script con el usuario previsto |
| `docker compose` pide variables | Falta `.env` o `PEDIDOS_COMPOSE_ENV_FILE` | Cargar las variables de la sección 4 |

## 12. Seguridad: estado y decisiones

Revisión del 2026-11-12. Sin fallas de código que impidan desplegar.

Controles verificados:

- permisos y roles en todas las vistas, con autorización por objeto en detalle y exportaciones;
- CSRF en todos los formularios POST, sin excepciones;
- sin SQL crudo, sin `|safe` y sin archivos subidos servidos públicamente;
- importación de catálogo limitada a Compras, con extensión y tamaño validados;
- auditoría de accesos e importaciones, y logs sin query string ni trazas;
- base MariaDB sin puerto publicado y solo en la red interna de Compose;
- `check --deploy` sin avisos con clave larga y `PEDIDOS_HTTPS=1`.

Estado de las decisiones de seguridad antes de producción:

- [x] **TLS:** no se habilita. Decisión del 2026-11-12: HTTP solo en red interna/VPN, sin exposición a Internet. El perfil `PEDIDOS_HTTPS=1` queda documentado por si cambia la exposición.
- [x] **Intentos de ingreso:** 10 fallos por IP en 15 minutos bloquean esa IP 15 minutos; implementado en Pedidos sobre la auditoría (T37).
- [x] **IP auditada:** se registra la IP de origen desde el proxy interno con `PEDIDOS_CONFIAR_PROXY=1`; no se confía en el encabezado si el proxy no está declarado (T35).
- [x] **Duración de sesión:** 8 horas absolutas desde el inicio, con cierre aunque la cookie siga vigente (T36).
- [x] **Respaldos:** el host genera, comprime y verifica el respaldo local diario con retención de 7 días; Dokploy administra la copia fuera del servidor a partir de esos `.sql.gz`. Queda por configurar y verificar la copia externa en Dokploy.

Riesgos y mitigaciones:

| Riesgo | Decisión | Fecha | Responsable |
|--------|----------|-------|-------------|
| HTTP sin TLS en red interna | Aceptado: red interna/VPN, sin exposición a Internet; `PEDIDOS_HTTPS=0` | 2026-11-12 | Responsable técnico |
| Sin límite de intentos de ingreso | Mitigado: 10 fallos por IP en 15 minutos, bloqueo de 15 minutos | 2026-11-13 | Responsable técnico |
| IP de auditoría detrás del proxy | Mitigado: IP de origen con `PEDIDOS_CONFIAR_PROXY=1` | 2026-11-13 | Responsable técnico |
| Pérdida del servidor | Mitigado: copia externa administrada por Dokploy desde los respaldos locales verificados | 2026-11-13 | Responsable técnico |

## 13. Criterio de cierre

- [ ] `db` y `web` saludables y acceso desde la red interna/VPN.
- [ ] Verificación funcional completa.
- [ ] Usuarios, servicios y catálogo real cargados.
- [ ] Respaldo manual válido, tarea diaria en el host y copia externa administrada por Dokploy.
- [ ] Restauración probada desde la copia externa en un entorno controlado.
- [ ] Aceptación del Solicitante.
- [ ] Tag de la versión desplegada y rollback documentado.
- [ ] Puesta en marcha registrada en `MEMORY.md`.
