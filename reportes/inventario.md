# Inventario de calidad — esquema crudo

Fuente: 8 archivos CSV de la carpeta `Insumos/` (dataset Olist, Brasil).
Base de datos: `olist.duckdb`, esquema `crudo`.
Todas las columnas cargadas como texto, sin corregir nada.

## a) Tablas crudas: filas y columnas

| Tabla | Archivo CSV | Filas | Columnas |
|---|---|---:|---:|
| pedidos | olist_orders_dataset.csv | 99,441 | 8 |
| items | olist_order_items_dataset.csv | 112,650 | 7 |
| pagos | olist_order_payments_dataset.csv | 103,886 | 5 |
| resenas | olist_order_reviews_dataset.csv | 99,224 | 7 |
| clientes | olist_customers_dataset.csv | 99,441 | 5 |
| productos | olist_products_dataset.csv | 32,951 | 9 |
| vendedores | olist_sellers_dataset.csv | 3,095 | 4 |
| traduccion | product_category_name_translation.csv | 71 | 2 |

## b) Hallazgos (cifras exactas)

### 1. Productos sin categoría
**610** productos tienen `product_category_name` vacío en `crudo.productos`.

### 2. review_id repetidos en resenas
- **789** valores de `review_id` aparecen más de una vez en `crudo.resenas`.
- **547** pedidos (`order_id`) tienen más de una reseña asociada.

### 3. Pedidos sin ningún producto en items
**775** pedidos de `crudo.pedidos` no tienen ninguna fila correspondiente en `crudo.items`.

### 4. Pedidos sin ningún pago
**1** pedido de `crudo.pedidos` no tiene ninguna fila correspondiente en `crudo.pagos`.

### 5. Categorías de producto que no aparecen en la tabla traduccion
**2** categorías no tienen traducción:
- `pc_gamer`
- `portateis_cozinha_e_preparadores_de_alimentos`

### 6. Pedidos con fechas inconsistentes
**189** pedidos donde la fecha de despacho (`order_delivered_carrier_date`) es anterior a la compra (`order_purchase_timestamp`), o la fecha de entrega al cliente (`order_delivered_customer_date`) es anterior al despacho.

### 7. Ejemplos de ciudades de vendedores mal escritas
10 ejemplos de `seller_city` en `crudo.vendedores` que contienen barra, coma o números:

| seller_city | Vendedores |
|---|---:|
| carapicuiba / sao paulo | 1 |
| rio de janeiro, rio de janeiro, brasil | 1 |
| 4482255 | 1 |
| sbc/sp | 1 |
| novo hamburgo, rio grande do sul, brasil | 1 |
| auriflama/sp | 1 |
| sp / sp | 1 |
| jacarei / sao paulo | 1 |
| rio de janeiro / rio de janeiro | 1 |
| pinhais/pr | 1 |

### 8. Clientes únicos
- `customer_id` únicos: **99,441** (uno por fila, igual que el total de filas)
- `customer_unique_id` únicos: **96,096** (algunos clientes tienen varios pedidos)
