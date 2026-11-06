# Notas de requisitos — Etapa 1

Fecha: 2026-11-03
Entrevistado: Solicitante del proyecto (rol de negocio)
Estado: cerrada y aprobada
Regla aplicada: solo negocio, sin decisiones de tecnología. Sin datos reales de personas ni información sensible de la institución.

## Contexto

El sistema reemplaza una aplicación anterior hecha en Visual FoxPro 6. El motivo declarado del reemplazo es actualizar la tecnología y ganar compatibilidad con los programas y sistemas actuales. FoxPro queda registrado como **restricción declarada** (sistema heredado), no como decisión de stack.

## Respuestas de la entrevista

| # | Tema | Respuesta registrada |
|---|------|----------------------|
| 1 | Problema y antecedente | Antes se usaba una aplicación en Visual FoxPro 6. |
| 2 | Motivo del reemplazo | Cambiar de tecnología y ser más compatible con los programas nuevos. |
| 3 | Cómo se mide el éxito | (a) cualquier servicio carga su pedido sin depender de una sola máquina; (b) el Excel/PDF sale listo para usar; (c) no se pierden ni se duplican pedidos. |
| 4 | Usuarios y roles | Los servicios del hospital hacen su pedido; Compras recibe el pedido y lo tramita para la compra. |
| 5 | Unidad del pedido | Los pedidos son **por servicio**, no por persona. La gente rota de lugar, por eso se eligió el criterio por servicio. |
| 6 | Importación del catálogo | La hace **solo Compras**. |
| 7 | "Solicita" | Puede ser una persona en particular o un subservicio. Es **opcional**. |
| 8 | Seguimiento de estado | Se pidió inicialmente, con estados comunes (aprobado, comprado, etc.). |
| 9 | Separación conceptual | El **estado** del pedido es distinto del **tipo/necesidad** del pedido. |
| 10 | Estados propuestos | Pendiente, Aprobado, Rechazado, En compra, Comprado, Entregado, Anulado: conformes. |
| 11 | Quién cambia el estado | Solo Compras. |
| 12 | Correcciones de estado | Compras debe poder volver atrás o corregir el estado. |
| 13 | Historial de cambios | Se consultó por historial y motivo; quedó sin efecto al retirarse el estado. |
| 14 | **Cambio de alcance** | **Se retira el seguimiento de estado del pedido**: por ahora no se necesita. |
| 15 | Registro de quién cargó | Con **servicio + fecha** alcanza; no se guarda el usuario que cargó el pedido. |
| 16 | Duplicados | Evitar el duplicado del pedido, salvo que haya pasado mucho tiempo. |
| 17 | Ventana de duplicado | **2 días**. |
| 18 | Criterio de duplicado | Mismo servicio + mismos insumos y cantidades. Pasados 2 días se puede repetir un pedido igual. |
| 19 | Acción ante duplicado | **Avisa** y la persona decide si guarda igual. |
| 20 | Pedido completo | Obligatorios: al menos un insumo y el servicio (asignado por el sistema). |
| 21 | Cantidad | Debe ser **mayor a 0**. |
| 22 | Necesidad | Es **obligatoria**. |
| 23 | Necesidad por pedido | **Una sola** necesidad por pedido; se mantienen los valores actuales. |
| 24 | Importación del catálogo | **Reemplaza todo** el catálogo. |
| 25 | Archivo inválido | **Avisa y no actualiza**: se conserva el catálogo anterior. |
| 26 | Edición y borrado | Los pedidos guardados **no se editan ni se eliminan**; si algo está mal, se carga uno nuevo. |
| 27 | Corte de conexión | Avisar que no se guardó y **no dejar pedido a medias**. |
| 28 | Otros sistemas | Sí hay otros sistemas; el puente es la **exportación a Excel y PDF**. |
| 29 | Volumen y acceso | ~15 servicios, más de 7 pedidos por día; computadora, celular y tablet; **solo red interna**. |
| 30 | Administración de usuarios | Se hace desde el **panel de administración** (rol Administrador), no directo en la base. El **historial se conserva**. |
| 31 | Fuera de alcance v1 | Conforme con la lista propuesta (ver sección 4 de la spec). |

## Reglas de negocio acordadas

1. El pedido pertenece al **servicio**; el historial del servicio se conserva aunque cambien las personas.
2. El pedido no tiene estado en esta versión.
3. Duplicado = mismo servicio + mismos insumos y cantidades dentro de 48 h; se advierte y se permite confirmar.
4. Obligatorios del pedido: servicio (automático), necesidad y al menos un insumo con cantidad > 0. "Solicita" y "Observación" son opcionales.
5. El catálogo se reemplaza completo y en forma atómica; un archivo inválido no toca el catálogo vigente.
6. Los pedidos guardados son inmutables.
7. Solo Compras importa el catálogo y consulta todos los servicios; cada servicio ve solo lo suyo.

## Decisiones y cambios de alcance

- 2026-11-03: se retira el seguimiento de estado del pedido (quedó como posible mejora futura).
- 2026-11-03: no se registra el usuario que carga el pedido; la identificación es servicio + fecha.
- 2026-11-03: se mantienen los seis valores de necesidad actuales.
- 2026-11-03: restricción declarada por el Solicitante: el sistema debe ejecutarse en un **contenedor Docker local**. Se resuelve en la Etapa 3 (entrevista técnica), no en la spec.
- 2026-11-03: **cambio de requisito** (Etapa 3): los usuarios se administran desde el panel de administración del sistema (rol Administrador) y no directo en la base. Roles resultantes: Administrador, Compras y Servicio.

## Preguntas abiertas al cerrar la etapa

1. ¿Se mantienen exactamente los seis valores de necesidad actuales?
2. ¿Cada cuánto se importa el catálogo SIDICO?
3. Contenido exacto del Excel y del PDF (campos, totales, firmas).
4. Trazabilidad: la constitución exige auditar acciones sensibles; "quién cargó" quedó fuera. Resolver en la spec.
5. Cómo se identifica el servicio del usuario en la base actual (hoy el nombre del usuario se usa como servicio).
