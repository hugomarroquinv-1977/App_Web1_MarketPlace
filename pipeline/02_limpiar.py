"""02_limpiar.py - Crea el esquema limpio a partir del esquema crudo.

Lee solo de crudo. Aplica 7 decisiones de limpieza sin borrar filas de pedidos ni items.
"""
from pathlib import Path

import duckdb

BASE = Path(__file__).resolve().parent.parent
DB_PATH = BASE / "olist.duckdb"

SQL = """
CREATE OR REPLACE TABLE limpio.pedidos AS
SELECT
    order_id AS id_pedido,
    customer_id AS id_cliente,
    order_status AS estado,
    CAST(NULLIF(order_purchase_timestamp, '') AS TIMESTAMP) AS fecha_compra,
    CAST(NULLIF(order_approved_at, '') AS TIMESTAMP) AS fecha_aprobacion,
    CAST(NULLIF(order_delivered_carrier_date, '') AS TIMESTAMP) AS fecha_despacho,
    CAST(NULLIF(order_delivered_customer_date, '') AS TIMESTAMP) AS fecha_entrega,
    CAST(NULLIF(order_estimated_delivery_date, '') AS TIMESTAMP) AS fecha_estimada,
    CASE
        WHEN order_delivered_carrier_date <> '' AND order_purchase_timestamp <> ''
             AND CAST(NULLIF(order_delivered_carrier_date, '') AS TIMESTAMP) < CAST(NULLIF(order_purchase_timestamp, '') AS TIMESTAMP)
        THEN TRUE
        WHEN order_delivered_customer_date <> '' AND order_delivered_carrier_date <> ''
             AND CAST(NULLIF(order_delivered_customer_date, '') AS TIMESTAMP) < CAST(NULLIF(order_delivered_carrier_date, '') AS TIMESTAMP)
        THEN TRUE
        ELSE FALSE
    END AS fecha_inconsistente
FROM crudo.pedidos;

CREATE OR REPLACE TABLE limpio.items AS
SELECT
    order_id AS id_pedido,
    CAST(order_item_id AS INTEGER) AS n_item,
    product_id AS id_producto,
    seller_id AS id_vendedor,
    CAST(NULLIF(shipping_limit_date, '') AS TIMESTAMP) AS fecha_limite_envio,
    CAST(price AS DECIMAL(12,2)) AS precio,
    CAST(freight_value AS DECIMAL(12,2)) AS flete
FROM crudo.items;

CREATE OR REPLACE TABLE limpio.pagos AS
WITH pagos_agrupados AS (
    SELECT
        order_id AS id_pedido,
        COUNT(*) AS n_pagos,
        SUM(CAST(payment_value AS DECIMAL(12,2))) AS total_pagado,
        arg_max(payment_type, CAST(payment_value AS DECIMAL(12,2))) AS tipo_pago_principal
    FROM crudo.pagos
    GROUP BY order_id
)
SELECT id_pedido, n_pagos, total_pagado, tipo_pago_principal
FROM pagos_agrupados;

CREATE OR REPLACE TABLE limpio.resenas AS
WITH resenas_ordenadas AS (
    SELECT
        order_id AS id_pedido,
        CAST(review_score AS INTEGER) AS calificacion,
        CAST(NULLIF(review_answer_timestamp, '') AS TIMESTAMP) AS fecha_respuesta,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY CAST(NULLIF(review_answer_timestamp, '') AS TIMESTAMP) DESC NULLS LAST) AS rn
    FROM crudo.resenas
)
SELECT id_pedido, calificacion, fecha_respuesta
FROM resenas_ordenadas
WHERE rn = 1;

CREATE OR REPLACE TABLE limpio.clientes AS
SELECT
    customer_id AS id_cliente,
    customer_unique_id AS id_cliente_unico,
    customer_zip_code_prefix AS codigo_postal,
    LOWER(TRIM(customer_city)) AS ciudad,
    UPPER(customer_state) AS estado
FROM crudo.clientes;

CREATE OR REPLACE TABLE limpio.vendedores AS
SELECT
    seller_id AS id_vendedor,
    seller_zip_code_prefix AS codigo_postal,
    CASE
        WHEN seller_city LIKE '%/%' THEN TRIM(SPLIT_PART(seller_city, '/', 1))
        WHEN seller_city LIKE '%,%' THEN TRIM(SPLIT_PART(seller_city, ',', 1))
        WHEN seller_city LIKE '%\\%' THEN TRIM(SPLIT_PART(seller_city, '\\', 1))
        ELSE LOWER(TRIM(seller_city))
    END AS ciudad,
    UPPER(seller_state) AS estado
FROM crudo.vendedores;

CREATE OR REPLACE TABLE limpio.productos AS
SELECT
    p.product_id AS id_producto,
    COALESCE(NULLIF(p.product_category_name, ''), 'sin_categoria') AS categoria,
    t.product_category_name_english AS categoria_ingles,
    CAST(NULLIF(p.product_name_lenght, '') AS INTEGER) AS largo_nombre,
    CAST(NULLIF(p.product_description_lenght, '') AS INTEGER) AS largo_descripcion,
    CAST(NULLIF(p.product_photos_qty, '') AS INTEGER) AS cant_fotos,
    CAST(NULLIF(p.product_weight_g, '') AS DECIMAL(12,2)) AS peso_g,
    CAST(NULLIF(p.product_length_cm, '') AS DECIMAL(12,2)) AS largo_cm,
    CAST(NULLIF(p.product_height_cm, '') AS DECIMAL(12,2)) AS alto_cm,
    CAST(NULLIF(p.product_width_cm, '') AS DECIMAL(12,2)) AS ancho_cm
FROM crudo.productos p
LEFT JOIN crudo.traduccion t
    ON p.product_category_name = t.product_category_name;
"""

con = duckdb.connect(str(DB_PATH))
con.execute("CREATE SCHEMA IF NOT EXISTS limpio")
for statement in SQL.strip().split(";"):
    stmt = statement.strip()
    if stmt:
        con.execute(stmt)
con.close()
print("Esquema limpio creado correctamente.")


def resumen_filas():
    con2 = duckdb.connect(str(DB_PATH), read_only=True)
    tablas = [
        "pedidos", "items", "pagos", "resenas",
        "clientes", "productos", "vendedores",
    ]
    print("\nFilas por tabla en esquema limpio:")
    for t in tablas:
        r = con2.execute(f"SELECT COUNT(*) FROM limpio.{t}").fetchone()
        print(f"  limpio.{t}: {r[0]:,} filas")
    con2.close()


if __name__ == "__main__":
    resumen_filas()
