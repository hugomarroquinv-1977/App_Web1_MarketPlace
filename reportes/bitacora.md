# Bitácora de limpieza

Esquema origen: `crudo` (sin modificar).
Esquema destino: `limpio`.
Base de datos: `olist.duckdb`.

---

## Decisión 1 — Nombres en español

| Tabla | Columnas renombradas | Filas afectadas |
|---|---|---:|
| pedidos | order_id→id_pedido, customer_id→id_cliente, order_status→estado | 99,441 |
| items | order_id→id_pedido, product_id→id_producto, seller_id→id_vendedor, price→precio, freight_value→flete | 112,650 |
| pagos | order_id→id_pedido | 99,440 |
| resenas | order_id→id_pedido | 98,673 |
| clientes | customer_id→id_cliente, customer_unique_id→id_cliente_unico | 99,441 |
| productos | product_id→id_producto | 32,951 |
| vendedores | seller_id→id_vendedor | 3,095 |

**Por qué:** Nombres de tabla y columna en español, minúscula y sin tildes, según las reglas del proyecto.

---

## Decisión 2 — Tipos de dato

| Tabla | Conversión | Filas afectadas |
|---|---|---:|
| pedidos | 5 columnas de fecha a TIMESTAMP (fecha_compra, fecha_aprobacion, fecha_despacho, fecha_entrega, fecha_estimada) | 99,441 |
| items | fecha_limite_envio a TIMESTAMP; precio y flete a DECIMAL(12,2); n_item a INTEGER | 112,650 |
| pagos | valor del pago a DECIMAL(12,2) | 99,440 |
| resenas | calificacion a INTEGER | 98,673 |
| productos | largo_nombre, largo_descripcion, cant_fotos a INTEGER; peso_g, largo_cm, alto_cm, ancho_cm a DECIMAL(12,2) | 32,951 |

**Por qué:** Preparar los datos para análisis (fechas comparables, números operables).

---

## Decisión 3 — Productos sin categoría y traducción

| Campo | Qué se hizo | Filas afectadas |
|---|---|---:|
| categoria | product_category_name vacío queda como 'sin_categoria' | 610 |
| categoria_ingles | Valor tomado de crudo.traduccion; si no hay traducción, se conserva NULL | 13 (categoría sin traducción) |

**Por qué:** Estandarizar la categoría y agregar el nombre en inglés para el tablero.

---

## Decisión 4 — Resenas: una fila por pedido

| Campo | Qué se hizo | Filas afectadas |
|---|---|---:|
| resenas | crudo.resenas: 99,224 filas → limpio.resenas: 98,673 filas | 551 filas eliminadas por consolidación |

**Por qué:** Un pedido con varias reseñas se reduce a una, conservando la de fecha_respuesta más reciente.
Columnas finales: id_pedido, calificacion, fecha_respuesta.

---

## Decisión 5 — Pagos: una fila por pedido

| Campo | Qué se hizo | Filas afectadas |
|---|---|---:|
| pagos | crudo.pagos: 103,886 filas → limpio.pagos: 99,440 filas | 4,446 filas eliminadas por consolidación |

**Por qué:** Un pedido con varios pagos se reduce a una fila con total_pagado (suma), n_pagos (cantidad) y tipo_pago_principal (tipo de mayor valor).

---

## Decisión 6 — Clientes y vendedores: ciudad y estado

| Tabla | Qué se hizo | Filas afectadas |
|---|---|---:|
| clientes | ciudad a minúscula y trim; estado a mayúscula; customer_unique_id→id_cliente_unico | 99,441 |
| vendedores | ciudad a minúscula y trim; estado a mayúscula; si ciudad tiene barra, coma o barra invertida, se conserva solo el texto anterior | 3,095 (18 con ciudad truncada) |

**Por qué:** Estandarizar texto de ciudad y estado para agrupamiento y filtros.

---

## Decisión 7 — Pedidos: fecha_inconsistente

| Campo | Qué se hizo | Filas afectadas |
|---|---|---:|
| fecha_inconsistente | Nueva columna booleana: TRUE cuando fecha_despacho < fecha_compra o fecha_entrega < fecha_despacho | 189 pedidos marcados como TRUE |

**Por qué:** Marcar pedidos con fechas ilógicas sin borrarlos.

---

## Resumen de filas — esquema limpio

| Tabla | Filas |
|---|---:|
| pedidos | 99,441 |
| items | 112,650 |
| pagos | 99,440 |
| resenas | 98,673 |
| clientes | 99,441 |
| productos | 32,951 |
| vendedores | 3,095 |

**Nota:** Ninguna fila de pedidos ni de items fue borrada. Las reducciones en pagos y resenas son consolidaciones (una fila por pedido), no borrados.
