# Changelog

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
