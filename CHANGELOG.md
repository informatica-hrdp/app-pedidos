# Changelog

## 1.6 (2026-12-17)

- El encabezado del PDF ya no muestra "Sistema de Gestión de Calidad", el código FG-68, la revisión ni la fecha de revisión.
- La leyenda "Sistema de Gestión de Compras" se traslada de debajo del logo a la esquina superior derecha, con 12 pt; el cambio alcanza al PDF que se abre al guardar y a los que se exportan después.

## 1.5 (2026-11-13)

- La sesión se cierra a las 8 horas de su inicio, aunque la cookie siga vigente.
- Diez intentos fallidos desde una misma IP en 15 minutos bloquean esa IP durante 15 minutos; el intento bloqueado responde 429 y no se registra como un fallo nuevo.
- La auditoría registra la IP de origen detrás del proxy inverso interno de Dokploy con `PEDIDOS_CONFIAR_PROXY=1`.
- Se descartó el SSO y la integración con Active Directory; se mantiene la autenticación local de Django con los roles actuales.
- El despliegue interno se definió sin TLS, solo en red interna/VPN y sin exposición a Internet; el riesgo de transporte sin cifrar queda documentado y aceptado.

## 1.4 (2026-11-12)

- La base MariaDB pasa a un servicio `db` separado del servicio `web` con Docker Compose; el `Dockerfile` ya no incluye MariaDB ni `cron`.
- El arranque de `web` espera a que `db` esté saludable, aplica migraciones y ejecuta Gunicorn como el usuario `pedidos`.
- Respaldo diario desde el host con `scripts/respaldo-host.sh`, compresión, verificación, retención de 7 días y restauración probada en una base descartable.
- Documentación actualizada para Compose: README, puesta en marcha, despliegue en servidor interno, respaldo/restauración y variables de entorno.
- Sin cambios funcionales en login, roles, pedidos, catálogo ni exportaciones.

## 1.3 (2026-11-10)

- Al guardar un pedido, su PDF FG-68 se abre en una ventana nueva para descargarlo o imprimirlo; la pestaña de carga queda vacía con el aviso "Pedido guardado", lista para cargar otro pedido.
- Si el pedido no se guarda por validación, error o duplicado sin confirmar, no se abre la ventana nueva y los datos cargados se conservan.
- Checklist de puesta en marcha con variables, volúmenes, primer administrador, datos iniciales, verificación funcional, respaldo/restauración y rollback.
- Guía de despliegue en servidor interno con Dokploy y repositorio Git privado.

## 1.2 (2026-11-06)

- Implementación del MVP de pedidos de insumos con Django y MariaDB: roles Administrador, Compras y Servicio; alta, consulta y detalle de pedidos; aviso de duplicados a 48 h; catálogo SIDICO; exportaciones Excel y PDF FG-68.
- Interfaz responsive con Tailwind CSS compilado y versionado, sin CDN.
- Contenedor único con MariaDB, Gunicorn y respaldo diario con retención de 7 días; procedimiento de restauración documentado.
- Auditoría de accesos, importaciones y cambios de administración; logs sin datos personales; plantilla de error 500 genérica.
- README operativo con arranque local, Docker, variables de entorno, respaldo y restauración.
- Límite de importación de catálogo ampliado a 20 MB.
- Ajustes de alta de pedidos: textos "Agregar insumo" y "Buscar insumo", búsqueda de insumos por código; PDF FG-68 sin nombre de institución y con "Sistema de Gestión de Compras" debajo del logo.
- Eliminación de la aplicación Flask heredada.

## 1.0 (2026-10-09, borrador sin probar)

- Primera versión: arnés base, 6 skills, 8 comandos, constitución base y biblioteca con 2 skills de Django.
