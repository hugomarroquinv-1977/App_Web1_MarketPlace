"""04_modelar.py - Crea el esquema estrella leyendo solo del esquema limpio.

No modifica el esquema limpio. Cada tabla usa CREATE OR REPLACE.
"""
from pathlib import Path

import duckdb

BASE = Path(__file__).resolve().parent.parent
DB_PATH = BASE / "olist.duckdb"

SQL = """
CREATE OR REPLACE TABLE estrella.dim_cliente AS
SELECT
    id_cliente,
    id_cliente_unico,
    ciudad,
    estado
FROM limpio.clientes;

CREATE OR REPLACE TABLE estrella.dim_producto AS
SELECT
    id_producto,
    categoria,
    categoria_ingles,
    peso_g
FROM limpio.productos;

CREATE OR REPLACE TABLE estrella.dim_vendedor AS
SELECT
    id_vendedor,
    ciudad,
    estado
FROM limpio.vendedores;

CREATE OR REPLACE TABLE estrella.dim_fecha AS
SELECT
    CAST(d AS DATE) AS fecha,
    CAST(strftime(d, '%Y') AS INTEGER) AS anio,
    CAST(strftime(d, '%m') AS INTEGER) AS mes,
    CAST(((CAST(strftime(d, '%m') AS INTEGER) - 1) / 3) + 1 AS INTEGER) AS trimestre,
    CAST(strftime(d, '%d') AS INTEGER) AS dia,
    CAST(strftime(d, '%u') AS INTEGER) AS dia_semana
FROM generate_series(
    (SELECT MIN(fecha_compra)::DATE FROM limpio.pedidos),
    (SELECT MAX(fecha_compra)::DATE FROM limpio.pedidos),
    INTERVAL 1 DAY
) AS t(d);

CREATE OR REPLACE TABLE estrella.dim_pedido AS
WITH ped_con_pago AS (
    SELECT
        p.id_pedido,
        p.estado,
        pa.tipo_pago_principal,
        pa.total_pagado,
        pa.n_pagos,
        r.calificacion,
        p.fecha_compra,
        p.fecha_entrega,
        p.fecha_estimada,
        p.fecha_inconsistente
    FROM limpio.pedidos p
    LEFT JOIN limpio.pagos pa ON p.id_pedido = pa.id_pedido
    LEFT JOIN limpio.resenas r ON p.id_pedido = r.id_pedido
)
SELECT
    id_pedido,
    estado,
    tipo_pago_principal,
    total_pagado,
    n_pagos,
    calificacion,
    CASE
        WHEN fecha_compra IS NOT NULL AND fecha_entrega IS NOT NULL
        THEN DATE_DIFF('day', fecha_compra, fecha_entrega)
        ELSE NULL
    END AS dias_entrega,
    CASE
        WHEN fecha_entrega IS NOT NULL AND fecha_estimada IS NOT NULL
        THEN fecha_entrega > fecha_estimada
        ELSE FALSE
    END AS entrega_tardia,
    fecha_inconsistente
FROM ped_con_pago;

CREATE OR REPLACE TABLE estrella.hechos_ventas AS
SELECT
    i.id_pedido,
    i.n_item AS numero_item,
    p.id_cliente,
    i.id_producto,
    i.id_vendedor,
    CAST(p.fecha_compra AS DATE) AS fecha_compra,
    i.precio,
    i.flete,
    (i.precio + i.flete) AS total
FROM limpio.items i
JOIN limpio.pedidos p ON i.id_pedido = p.id_pedido;
"""

con = duckdb.connect(str(DB_PATH))
con.execute("CREATE SCHEMA IF NOT EXISTS estrella")
for statement in SQL.strip().split(";"):
    stmt = statement.strip()
    if stmt:
        con.execute(stmt)
con.close()
print("Esquema estrella creado correctamente.")


def resumen():
    con2 = duckdb.connect(str(DB_PATH), read_only=True)

    print("\n=== a) Filas de cada tabla del esquema estrella ===")
    tablas = [
        "dim_cliente", "dim_producto", "dim_vendedor", "dim_fecha",
        "dim_pedido", "hechos_ventas",
    ]
    for t in tablas:
        r = con2.execute(f"SELECT COUNT(*) FROM estrella.{t}").fetchone()
        print(f"  estrella.{t}: {r[0]:,} filas")

    print("\n=== b) hechos_ventas vs limpio.items ===")
    r1 = con2.execute("SELECT COUNT(*), SUM(precio) FROM limpio.items").fetchone()
    r2 = con2.execute("SELECT COUNT(*), SUM(precio) FROM estrella.hechos_ventas").fetchone()
    print(f"  limpio.items:      {r1[0]:,} filas, suma precio={r1[1]:,.2f}")
    print(f"  hechos_ventas:     {r2[0]:,} filas, suma precio={r2[1]:,.2f}")
    print(f"  Filas iguales: {r1[0] == r2[0]} | Suma precio igual: {r1[1] == r2[1]}")

    print("\n=== c) Filas huérfanas en hechos_ventas ===")
    h = con2.execute("SELECT COUNT(*) FROM estrella.hechos_ventas").fetchone()[0]

    hu_cliente = con2.execute("""SELECT COUNT(*) FROM estrella.hechos_ventas h
WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_cliente c WHERE c.id_cliente = h.id_cliente)""").fetchone()[0]
    print(f"  sin cliente: {hu_cliente}")

    hu_producto = con2.execute("""SELECT COUNT(*) FROM estrella.hechos_ventas h
WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_producto p WHERE p.id_producto = h.id_producto)""").fetchone()[0]
    print(f"  sin producto: {hu_producto}")

    hu_vendedor = con2.execute("""SELECT COUNT(*) FROM estrella.hechos_ventas h
WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_vendedor v WHERE v.id_vendedor = h.id_vendedor)""").fetchone()[0]
    print(f"  sin vendedor: {hu_vendedor}")

    hu_fecha = con2.execute("""SELECT COUNT(*) FROM estrella.hechos_ventas h
WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_fecha f WHERE f.fecha = h.fecha_compra)""").fetchone()[0]
    print(f"  sin fecha: {hu_fecha}")

    hu_pedido = con2.execute("""SELECT COUNT(*) FROM estrella.hechos_ventas h
WHERE NOT EXISTS (SELECT 1 FROM estrella.dim_pedido p WHERE p.id_pedido = h.id_pedido)""").fetchone()[0]
    print(f"  sin pedido: {hu_pedido}")

    total_huerfanas = hu_cliente + hu_producto + hu_vendedor + hu_fecha + hu_pedido
    print(f"  Total filas huérfanas: {total_huerfanas}")

    con2.close()


if __name__ == "__main__":
    resumen()
