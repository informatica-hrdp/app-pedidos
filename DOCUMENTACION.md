# Sistema Hospitalario - Gestión de Pedidos de Insumos

Este documento describe los requerimientos, la arquitectura, el estado actual del proyecto y las reglas de negocio implementadas para la aplicación de Pedidos del Hospital Diego Paroissien.

## 1. Descripción General del Proyecto

Aplicación web para gestionar pedidos de insumos médicos en un entorno hospitalario. Permite a los usuarios autenticarse, crear pedidos de insumos con autocompletado en tiempo real, consultar pedidos por período y servicio, importar catálogos de insumos desde Excel (SIDICO) y exportar pedidos individuales o masivos a Excel y PDF.

## 2. Stack Tecnológico y Arquitectura

- **Backend:** Python con **Flask**.
- **Base de Datos:** MySQL (`mysql-connector-python`).
- **Procesamiento de Datos:** `pandas`, `openpyxl`.
- **Generación de PDFs:** `reportlab` (orientación horizontal / landscape).
- **Frontend:** HTML5, Tailwind CSS (vía CDN), Vanilla JavaScript (Fetch API, eventos reactivos en tiempo real).
- **Configuración:** Variables de entorno (`.env`).

## 3. Módulos Implementados

### A. Autenticación y Control de Acceso
- **Login:** `/login` (vista) y `/api/login` (API). Valida usuario/contraseña contra `t_usuarios` (soporta contraseñas con hash y migración paulatina).
- **Logout:** `/logout` — limpia la sesión del usuario.
- **Protección de rutas:** Función `login_required()` que verifica `session["user_id"]`.
- **Roles y permisos:** Se basa en la columna `APLICACIONES` (debe contener "PEDIDOS") y en el nombre de usuario (`NOMBRE == "COMPRAS"` vs usuarios de servicios normales).

### B. Menú Principal
- `/` — Redirige a `menu_compras.html` o `menu_usuario.html` según el rol.
- `/menu_compras` — Menú específico para usuarios con rol COMPRAS (hacer pedido, consultar pedidos, importar catálogo SIDICO).

### C. Pedidos de Insumos (`/pedido`)
- **Datos generales del pedido:**
  - `Servicio`: Solo lectura, asignado automáticamente al usuario en sesión.
  - `Solicita`: Nombre del solicitante.
  - `Necesidad`: Prioridad (Prioridad Baja, Prioridad Media, Urgente, Inmediatamente, Por Receta, Por Licitación).
  - `Fecha`: Fecha del pedido (por defecto hoy).
  - `Observación`: Observaciones generales del encabezado.
- **Búsqueda interactiva con autocompletado en lista desplegable:**
  - Búsqueda en tiempo real mediante el evento `input` con debounce de 200 ms y cancelación de peticiones con `AbortController`.
  - Backend optimizado: busca por múltiples palabras y por código en `t_insumos_todo`, con ranking de coincidencia y límite de 40 registros (`LIMIT 40`) para respuesta instantánea.
  - **Visualización en la lista desplegable:** Muestra únicamente la **Descripción** (con el texto buscado resaltado) y la **Presentación** en la misma línea para una lectura ágil y limpia.
  - **Navegación con teclado:** Permite desplazarse con flechas `↓` y `↑`, seleccionar con `Enter` y cerrar con `Escape`.
- **Ventana de selección y cantidad:**
  - Muestra detallados el **Código**, **Sub Insumo**, **Descripción**, campo de **Observación / Características** (ubicado inmediatamente debajo de la descripción), **Presentación** y **Cantidad Solicitada**.
  - **Observación por ítem:** Si el usuario ingresa una observación, esta se anexa automáticamente al final de la descripción separada por un guión: `[Descripción] - [Observación]`.
- **Detalle del pedido:**
  - Tabla dinámica con Código, SubInsumo, Descripción (con observación si aplica), Presentación, Cantidad y botón para eliminar ítem.
- **Acciones:**
  - `Guardar Pedido`: Envía encabezado y detalle a la base de datos vía `/guardar_pedido`.
  - `Excel`: Descarga el pedido en formato `.xlsx`.
  - `PDF`: Descarga el pedido en formato `.pdf` con membrete hospitalario.
  - `Nuevo Pedido`: Limpia el formulario para un nuevo registro.

### D. Consulta de Pedidos (`/consulta_pedidos`)
- Filtros por rango de fechas (desde / hasta), servicio y nivel de necesidad.
- Si el usuario es de COMPRAS, puede consultar cualquier servicio.
- Si es un usuario normal, la consulta restringe automáticamente los resultados a su propio servicio.
- Endpoint `/api/consulta_pedidos` devuelve los registros filtrados en JSON.
- Exportación de la consulta a Excel (`/exportar_consulta_excel`).

### E. Listado y Detalle General de Pedidos
- `/pedidos`: Muestra el historial completo de pedidos registrados (`templates/pedidos.html`).
- `/pedido/<id>`: Permite ver el detalle individual de un pedido existente (`templates/ver_pedido.html`).

### F. Importación de Insumos SIDICO (`/importar_insumos`)
- Carga masiva del catálogo de insumos hospitalarios desde archivos Excel exportados del sistema SIDICO (`/api/importar_insumos`).

## 4. Esquema de Base de Datos

### Tablas Principales

| Tabla | Campos Principales | Descripción |
|-------|--------------------|-------------|
| `t_usuarios` | `ID_USUARIO`, `USUARIO`, `PASSWORD`, `NOMBRE`, `ID_SERVICIO`, `APLICACIONES`, `ESTADO` | Usuarios y permisos del sistema hospitalario |
| `pedido` | `ID_PEDIDO`, `FECHA`, `HORA`, `SERVICIO`, `SOLICITA`, `NECESIDAD`, `OBSERVACION` | Encabezado de cada pedido |
| `pedido_detalle` | `ID_PEDIDO_DETA`, `ID_PEDIDO`, `CODIGO`, `SUBINS`, `DESCRIPCION`, `UNIDAD`, `PRESENTACION`, `CANTIDAD` | Ítems y cantidades solicitadas por pedido |
| `t_insumos_todo` | `ID_INSUMOS`, `INSUMO`, `SUBINS`, `DESCRIPCI`, `PRESENTACI`, `SOLICITADO`, `PRECIO_REF`, `ESTADO` | Catálogo maestro de insumos SIDICO |

## 5. Endpoints de la API

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/login` | Vista de inicio de sesión |
| POST | `/api/login` | Autenticación con verificación de credenciales |
| GET | `/logout` | Cierre de sesión del usuario |
| GET | `/` | Enrutamiento inicial según rol de usuario |
| GET | `/menu_compras` | Menú principal de Compras |
| GET | `/pedido` | Formulario de nuevo pedido de insumos |
| GET | `/buscar_insumos?q={texto}` | Búsqueda optimizada de insumos con autocompletado |
| POST | `/guardar_pedido` | Inserta encabezado y detalle del pedido en la base de datos |
| GET | `/pedidos` | Listado general de todos los pedidos |
| GET | `/pedido/<id>` | Visualización detallada de un pedido |
| GET | `/consulta_pedidos` | Vista de consulta con filtros |
| GET | `/api/consulta_pedidos` | API de consulta de pedidos filtrada |
| GET | `/exportar_consulta_excel` | Exporta la consulta filtrada a Excel |
| GET | `/exportar_excel/<id>` | Exporta pedido individual a Excel |
| GET | `/exportar_pdf/<id>` | Exporta pedido individual a PDF |
| GET | `/importar_insumos` | Vista para importación de insumos SIDICO |
| POST | `/api/importar_insumos` | Procesa y carga el archivo Excel de insumos en la base de datos |

## 6. Variables de Entorno (`.env`)

| Variable | Propósito |
|----------|-----------|
| `DB_HOST` | Dirección IP o host del servidor MySQL |
| `DB_USER` | Usuario de la base de datos MySQL |
| `DB_PASS` | Contraseña de la base de datos MySQL |
| `DB_NAME` | Nombre de la base de datos (`hospital1`) |
| `DB_PORT` | Puerto de conexión MySQL (habitualmente 3306) |

> [!CAUTION]
> El archivo `.env` contiene credenciales confidenciales de la base de datos y se encuentra excluido del control de versiones mediante `.gitignore`.

## 7. Dependencias del Proyecto (`requirements.txt`)

```txt
flask==3.1.3
mysql-connector-python==26.7.0
pandas==3.0.5
openpyxl==3.1.5
reportlab>=4.2.5
python-dotenv==1.2.3
Werkzeug>=3.0.0
```

Para instalar las dependencias en un nuevo entorno:
```bash
pip install -r requirements.txt
```

---
*Hospital Interzonal General de Agudos "Dr. Diego Paroissien" - Módulo de Pedidos.*
