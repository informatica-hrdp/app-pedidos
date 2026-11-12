# Despliegue en servidor interno con Dokploy

Guía para pasar la aplicación de la máquina del Responsable técnico a un servidor interno. Supone servidor accesible por red interna o VPN, Docker y Dokploy ya instalados, y un repositorio Git privado accesible desde el servidor.

El agente no ejecuta el despliegue, no hace push y no toca el servidor. Los pasos marcados **[humano]** los ejecuta una persona.

## 0. Antes de empezar

- La máquina de desarrollo solo tiene datos de prueba: usuario `admin_local`, contraseñas ficticias y catálogo de ejemplo. No se migran al servidor.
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

Crear el tag de la versión:

```sh
git tag -a v1.3.0 -m "Versión 1.3.0"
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
| Repositorio y rama | El repositorio privado, rama `master` |
| Build | Dockerfile |
| Ruta del Dockerfile | `./Dockerfile` |
| Contexto | `.` |
| Puerto interno | `8000` |
| Healthcheck | `/login` en el puerto `8000` |
| Réplicas | `1` (la imagen incluye MariaDB; no escalar) |
| Política de reinicio | Siempre |

### Volúmenes

| Ruta en el contenedor | Uso |
|-----------------------|-----|
| `/var/lib/mysql` | Base MariaDB persistente |
| `/respaldos` | Respaldos diarios comprimidos |

Preferir rutas del host (bind mount) si Dokploy lo permite, por ejemplo `<RUTA_EN_SERVIDOR>/datos` y `<RUTA_EN_SERVIDOR>/respaldos`. Así los respaldos se copian y verifican desde el servidor sin entrar al contenedor.

- No montar nada sobre `/app`.
- No borrar ni recrear los volúmenes durante una actualización.
- El arranque ajusta permisos de `/var/lib/mysql` y `/respaldos`, por eso el contenedor necesita iniciar como root y luego baja privilegios para la aplicación.

### Red

- Publicar **solo** en la red interna o VPN. No exponer el puerto a Internet.
- Si Dokploy exige un dominio, usar un nombre interno (`pedidos.interno`) resuelto por DNS interno.
- Sin TLS, las credenciales viajan en claro dentro de la red. Si la red no es de confianza, habilitar TLS en Dokploy y usar `PEDIDOS_HTTPS=1`.

## 4. Variables de entorno **[humano]**

| Variable | Valor |
|----------|-------|
| `DJANGO_SECRET_KEY` | Clave larga y aleatoria, guardada como secreto |
| `PEDIDOS_DB_PASSWORD` | Clave nueva; solo `A-Za-z0-9._~!@#%^&*()+=:-` |
| `DJANGO_ALLOWED_HOSTS` | `pedidos.interno,<IP_DEL_SERVIDOR>,localhost,127.0.0.1` |
| `DJANGO_DEBUG` | `0` |
| `PEDIDOS_HTTPS` | `0` sin TLS; `1` con TLS |
| `PEDIDOS_CSRF_TRUSTED_ORIGINS` | Vacío sin TLS; `https://pedidos.interno` con TLS |
| `PEDIDOS_DB_ENGINE` | `mysql` (ya definido en la imagen) |
| `PEDIDOS_DB_NAME` | `pedidos` |
| `PEDIDOS_DB_USER` | `pedidos` |
| `PEDIDOS_DB_HOST` | `127.0.0.1` |
| `PEDIDOS_DB_PORT` | `3306` |

Generar cada clave por separado:

```sh
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

No reutilizar las claves de desarrollo ni guardarlas en el repositorio. Si una clave se filtra, rotarla en Dokploy, redesplegar y volver a crear los usuarios si corresponde.

## 5. Primer despliegue **[humano]**

1. Desplegar y seguir los logs. El primer arranque tarda por la inicialización de MariaDB.
2. Confirmar en los logs:
   - MariaDB inicializada y respondiendo;
   - base y usuario creados;
   - migraciones aplicadas;
   - `cron` programado a las 03:00;
   - Gunicorn escuchando en `0.0.0.0:8000`.
3. Verificar el healthcheck en estado saludable.
4. Probar desde otra máquina de la red o VPN:

   ```sh
   curl -I http://pedidos.interno:8000/login
   ```

   Debe responder `200` y servirse `/static/css/app.css`.

## 6. Administración inicial **[humano]**

Desde la terminal de Dokploy:

```sh
docker exec -u pedidos -it <CONTENEDOR> python manage.py createsuperuser
docker exec -u pedidos -it <CONTENEDOR> python manage.py shell -c "from django.contrib.auth.models import Group; from cuentas.models import Usuario; u = Usuario.objects.get(username='<USUARIO>'); u.groups.add(Group.objects.get(name='Administrador'))"
```

Después, desde `/admin/`:

1. Crear los servicios.
2. Crear los usuarios con su servicio asignado.
3. Asignar los grupos `Administrador`, `Compras` o `Servicio`.
4. Verificar que cada usuario tenga un solo servicio.
5. Importar el catálogo SIDICO desde `/catalogo/importar` con un usuario de Compras.

No crear usuarios con las claves de prueba de la máquina de desarrollo.

## 7. Verificación funcional

Completar el checklist de [`puesta-en-marcha.md`](puesta-en-marcha.md), sección 7. Además:

- [ ] Acceso desde una máquina de la red o VPN, no solo desde el servidor.
- [ ] Un usuario de Servicio no puede ver pedidos de otro servicio.
- [ ] Un usuario de Compras consulta todos los servicios e importa el catálogo.
- [ ] Un administrador cambia el servicio de un usuario desde `/admin/`.

## 8. Respaldo y restauración

El respaldo corre a las 03:00 dentro del contenedor y conserva 7 días. Verificar:

```sh
docker exec <CONTENEDOR> /app/scripts/respaldo.sh
docker exec <CONTENEDOR> ls -lh /respaldos
docker exec <CONTENEDOR> sh -c 'gzip -t /respaldos/pedidos-$(date +%F).sql.gz && echo "respaldo válido"'
docker exec <CONTENEDOR> tail -n 20 /var/log/pedidos-respaldo.log
```

- [ ] Respaldo manual válido.
- [ ] Tarea de `cron` programada y respaldo del día siguiente presente.
- [ ] Copia de resguardo fuera del servidor (los respaldos quedan en el mismo servidor).
- [ ] Restauración probada en un entorno controlado, nunca sobre producción.

El procedimiento de restauración está en el [`README.md`](../README.md), sección Restauración.

## 9. Actualizaciones

1. Ejecutar los checks locales y crear el tag nuevo.
2. Subir el tag y la rama (`git push --tags`).
3. En Dokploy, redesplegar la aplicación.
4. El arranque aplica las migraciones pendientes.
5. Verificar healthcheck, `/login` y un flujo de alta de pedido.
6. No borrar los volúmenes.

Antes de actualizar, hacer un respaldo manual.

## 10. Rollback

1. Conservar la imagen y el tag anterior.
2. Si falla una migración o hay datos inconsistentes, detener el servicio, restaurar el último respaldo válido y volver al tag anterior.
3. Verificar `/login`, consulta de pedidos y catálogo.
4. Registrar qué se hizo, cuándo y quién lo autorizó.

## 11. Problemas comunes

| Síntoma | Causa probable | Solución |
|---------|----------------|----------|
| Dokploy no clona | Credencial, URL o firewall | Probar el clonado desde el servidor |
| `DisallowedHost` | Falta el host o la IP en `DJANGO_ALLOWED_HOSTS` | Agregar el nombre interno y la IP |
| `CSRF verification failed` con TLS | Falta origen confiable | `PEDIDOS_HTTPS=1` y `PEDIDOS_CSRF_TRUSTED_ORIGINS=https://...` |
| Healthcheck no pasa al inicio | MariaDB todavía inicializando | Revisar logs y esperar el período de gracia de 90 s |
| Error de acceso a la base | Caracteres inválidos en `PEDIDOS_DB_PASSWORD` | Usar solo los caracteres permitidos |
| 502 desde el proxy | Gunicorn no escucha o puerto mal configurado | Verificar puerto `8000` y logs |
| Estáticos sin estilos | `collectstatic` falló en la imagen | Reconstruir la imagen y revisar el build |
| Respaldo con permisos denegados | Volumen con dueño incorrecto | Revisar el montaje y reiniciar el contenedor |

## 12. Seguridad: estado y decisiones pendientes

Revisión del 2026-11-12. Sin fallas de código que impidan desplegar.

Controles verificados:

- permisos y roles en todas las vistas, con autorización por objeto en detalle y exportaciones;
- CSRF en todos los formularios POST, sin excepciones;
- sin SQL crudo, sin `|safe` y sin archivos subidos servidos públicamente;
- importación de catálogo limitada a Compras, con extensión y tamaño validados;
- auditoría de accesos e importaciones, y logs sin query string ni trazas;
- `check --deploy` sin avisos con clave larga y `PEDIDOS_HTTPS=1`.

Decisiones pendientes antes de producción:

- [ ] **TLS**: habilitarlo en Dokploy con `PEDIDOS_HTTPS=1` y `PEDIDOS_CSRF_TRUSTED_ORIGINS` (recomendado), o aceptar HTTP interno restringido a VPN y segmento de red, con aprobación registrada.
- [ ] **Intentos de ingreso**: limitar en el proxy de Dokploy o con fail2ban (recomendado), o aceptar el riesgo de fuerza bruta.
- [ ] **IP auditada**: definir si se confía en `X-Forwarded-For` del proxy o se documenta que se registra la IP del proxy.
- [ ] **Duración de sesión**: definir una duración menor a la predeterminada (dos semanas), por ejemplo 8 a 12 horas.
- [ ] **Respaldos**: definir copia fuera del servidor y quién verifica el respaldo diario.

Riesgos aceptados:

| Riesgo | Decisión | Fecha | Responsable |
|--------|----------|-------|-------------|
| HTTP sin TLS en red interna | Pendiente | | |
| Sin límite de intentos de ingreso | Pendiente | | |
| IP de auditoría detrás del proxy | Pendiente | | |

## 13. Criterio de cierre

- [ ] Healthcheck saludable y acceso desde la red interna/VPN.
- [ ] Verificación funcional completa.
- [ ] Usuarios, servicios y catálogo real cargados.
- [ ] Respaldo manual válido, tarea diaria y copia fuera del servidor.
- [ ] Restauración probada en un entorno controlado.
- [ ] Aceptación del Solicitante.
- [ ] Tag de la versión desplegada y rollback documentado.
- [ ] Puesta en marcha registrada en `MEMORY.md`.
