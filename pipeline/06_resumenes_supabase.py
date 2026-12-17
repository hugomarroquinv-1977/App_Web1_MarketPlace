"""06_resumenes_supabase.py - Crea las tablas resumen del tablero en Supabase.

Lee DATABASE_URL de .env (con python-dotenv) usando sslmode=require.
Crea en el esquema estrella las tablas resumen que alimentan los indicadores
y las 7 preguntas del tablero, ya agrupadas por año, mes, estado del cliente
y las dimensiones que usan los filtros, con sus índices.
Se puede volver a ejecutar sin fallar: elimina y vuelve a crear cada tabla.
Nunca imprime la cadena de conexión.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import psycopg2

BASE = Path(__file__).resolve().parent.parent
ENV_PATH = BASE / ".env"

# Cada elemento: (tabla, SQL de creación como SELECT, lista de índices)
# Los índices se definen como (nombre_indice, columnas)
RESUMENES = [
    (
        "resumen_ventas_anio_estado",
        """
        WITH ventas AS (
            SELECT f.anio,
                   c.estado AS estado_cliente,
                   SUM(h.precio)::numeric AS ventas,
                   SUM(h.flete)::numeric AS flete,
                   COUNT(DISTINCT h.id_pedido) AS pedidos,
                   COUNT(p.calificacion) AS filas_con_calificacion,
                   COALESCE(SUM(p.calificacion), 0)::numeric AS suma_calificacion
            FROM estrella.hechos_ventas h
            JOIN estrella.dim_fecha f ON h.fecha_compra = f.fecha
            JOIN estrella.dim_cliente c ON h.id_cliente = c.id_cliente
            LEFT JOIN estrella.dim_pedido p ON h.id_pedido = p.id_pedido
            GROUP BY f.anio, c.estado
        ),
        entrega AS (
            SELECT x.anio,
                   x.estado_cliente,
                   COUNT(*) FILTER (WHERE p.entrega_tardia = TRUE) AS pedidos_tardios,
                   COUNT(*) FILTER (WHERE p.dias_entrega IS NOT NULL) AS pedidos_con_dias
            FROM (
                SELECT DISTINCT h.id_pedido, f.anio, c.estado AS estado_cliente
                FROM estrella.hechos_ventas h
                JOIN estrella.dim_fecha f ON h.fecha_compra = f.fecha
                JOIN estrella.dim_cliente c ON h.id_cliente = c.id_cliente
            ) x
            JOIN estrella.dim_pedido p ON x.id_pedido = p.id_pedido
            GROUP BY x.anio, x.estado_cliente
        )
        SELECT v.anio,
               v.estado_cliente,
               v.ventas,
               v.flete,
               v.pedidos,
               v.filas_con_calificacion,
               v.suma_calificacion,
               COALESCE(e.pedidos_tardios, 0) AS pedidos_tardios,
               COALESCE(e.pedidos_con_dias, 0) AS pedidos_con_dias
        FROM ventas v
        LEFT JOIN entrega e
               ON v.anio = e.anio AND v.estado_cliente = e.estado_cliente
        """,
        [
            ("idx_res_ventas_anio_estado_ae", ("anio", "estado_cliente")),
            ("idx_res_ventas_anio_estado_ea", ("estado_cliente", "anio")),
        ],
    ),
    (
        "resumen_clientes_anio_estado",
        """
        SELECT DISTINCT f.anio,
               c.estado AS estado_cliente,
               c.id_cliente_unico
        FROM estrella.hechos_ventas h
        JOIN estrella.dim_fecha f ON h.fecha_compra = f.fecha
        JOIN estrella.dim_cliente c ON h.id_cliente = c.id_cliente
        """,
        [
            ("idx_res_clientes_anio_estado_ae", ("anio", "estado_cliente")),
            ("idx_res_clientes_anio_estado_ea", ("estado_cliente", "anio")),
        ],
    ),
    (
        "resumen_ventas_mes_estado",
        """
        SELECT f.anio,
               f.mes,
               c.estado AS estado_cliente,
               SUM(h.precio)::numeric AS ventas,
               COUNT(DISTINCT h.id_pedido) AS pedidos
        FROM estrella.hechos_ventas h
        JOIN estrella.dim_fecha f ON h.fecha_compra = f.fecha
        JOIN estrella.dim_cliente c ON h.id_cliente = c.id_cliente
        GROUP BY f.anio, f.mes, c.estado
        """,
        [
            ("idx_res_ventas_mes_estado_ae", ("anio", "estado_cliente")),
            ("idx_res_ventas_mes_estado_ea", ("estado_cliente", "anio")),
        ],
    ),
    (
        "resumen_categorias_anio_estado",
        """
        SELECT f.anio,
               c.estado AS estado_cliente,
               p.categoria_ingles,
               SUM(h.precio)::numeric AS ventas
        FROM estrella.hechos_ventas h
        JOIN estrella.dim_producto p ON h.id_producto = p.id_producto
        JOIN estrella.dim_fecha f ON h.fecha_compra = f.fecha
        JOIN estrella.dim_cliente c ON h.id_cliente = c.id_cliente
        GROUP BY f.anio, c.estado, p.categoria_ingles
        """,
        [
            ("idx_res_categorias_ae_cat", ("anio", "estado_cliente", "categoria_ingles")),
            ("idx_res_categorias_ea", ("estado_cliente", "anio")),
        ],
    ),
    (
        "resumen_pagos_anio_estado",
        """
        SELECT f.anio,
               c.estado AS estado_cliente,
               p.tipo_pago_principal,
               COUNT(DISTINCT h.id_pedido) AS pedidos
        FROM estrella.hechos_ventas h
        JOIN estrella.dim_fecha f ON h.fecha_compra = f.fecha
        JOIN estrella.dim_cliente c ON h.id_cliente = c.id_cliente
        JOIN estrella.dim_pedido p ON h.id_pedido = p.id_pedido
        GROUP BY f.anio, c.estado, p.tipo_pago_principal
        """,
        [
            ("idx_res_pagos_ae_tipo", ("anio", "estado_cliente", "tipo_pago_principal")),
            ("idx_res_pagos_ea", ("estado_cliente", "anio")),
        ],
    ),
    (
        "resumen_entrega_mes_estado",
        """
        SELECT x.anio,
               x.mes,
               x.estado_cliente,
               COUNT(*) AS pedidos_con_dias,
               COUNT(*) FILTER (WHERE p.entrega_tardia = TRUE) AS pedidos_tardios,
               SUM(p.dias_entrega)::numeric AS suma_dias_entrega
        FROM (
            SELECT DISTINCT h.id_pedido, f.anio, f.mes, c.estado AS estado_cliente
            FROM estrella.hechos_ventas h
            JOIN estrella.dim_fecha f ON h.fecha_compra = f.fecha
            JOIN estrella.dim_cliente c ON h.id_cliente = c.id_cliente
        ) x
        JOIN estrella.dim_pedido p ON x.id_pedido = p.id_pedido
        WHERE p.dias_entrega IS NOT NULL
        GROUP BY x.anio, x.mes, x.estado_cliente
        """,
        [
            ("idx_res_entrega_mes_estado_ae", ("anio", "estado_cliente")),
            ("idx_res_entrega_mes_estado_ea", ("estado_cliente", "anio")),
        ],
    ),
    (
        "resumen_satisfaccion_anio_estado",
        """
        SELECT f.anio,
               c.estado AS estado_cliente,
               p.calificacion,
               p.entrega_tardia,
               COUNT(DISTINCT h.id_pedido) AS pedidos
        FROM estrella.hechos_ventas h
        JOIN estrella.dim_fecha f ON h.fecha_compra = f.fecha
        JOIN estrella.dim_cliente c ON h.id_cliente = c.id_cliente
        JOIN estrella.dim_pedido p ON h.id_pedido = p.id_pedido
        WHERE p.calificacion IS NOT NULL
        GROUP BY f.anio, c.estado, p.calificacion, p.entrega_tardia
        """,
        [
            ("idx_res_satisfaccion_ae_cal", ("anio", "estado_cliente", "calificacion")),
            ("idx_res_satisfaccion_ea", ("estado_cliente", "anio")),
        ],
    ),
    (
        "resumen_vendedores_anio_estado",
        """
        SELECT f.anio,
               c.estado AS estado_cliente,
               v.ciudad AS vendedor_ciudad,
               v.estado AS vendedor_estado,
               SUM(h.precio)::numeric AS ventas,
               COUNT(DISTINCT h.id_pedido) AS pedidos
        FROM estrella.hechos_ventas h
        JOIN estrella.dim_vendedor v ON h.id_vendedor = v.id_vendedor
        JOIN estrella.dim_fecha f ON h.fecha_compra = f.fecha
        JOIN estrella.dim_cliente c ON h.id_cliente = c.id_cliente
        GROUP BY f.anio, c.estado, v.ciudad, v.estado
        """,
        [
            ("idx_res_vendedores_ae_ciudad", ("anio", "estado_cliente", "vendedor_ciudad", "vendedor_estado")),
            ("idx_res_vendedores_ea", ("estado_cliente", "anio")),
        ],
    ),
]


def leer_url():
    """Lee DATABASE_URL de .env sin mostrarla."""
    load_dotenv(dotenv_path=ENV_PATH, override=False)
    url = os.getenv("DATABASE_URL")
    if not url or url.strip() == "" or url.strip() == "PEGUE_AQUI_SU_CADENA":
        return None
    return url.strip()


def main():
    print("=== Creación de tablas resumen del tablero en Supabase ===")
    url = leer_url()
    if url is None:
        print("ERROR: No se encontró DATABASE_URL en .env.")
        sys.exit(1)

    print("Conectando a Supabase (sslmode=require)...")
    conn = psycopg2.connect(
        url,
        sslmode="require",
        connect_timeout=15,
        options="-c statement_timeout=0 -c lock_timeout=15000",
    )
    conn.autocommit = False
    cur = conn.cursor()
    try:
        for tabla, select_sql, indices in RESUMENES:
            cur.execute(f"DROP TABLE IF EXISTS estrella.{tabla}")
            cur.execute(
                f"CREATE TABLE estrella.{tabla} AS {select_sql.strip()}"
            )
            for nombre_idx, columnas in indices:
                cols_sql = ", ".join(columnas)
                cur.execute(
                    f"CREATE INDEX {nombre_idx} ON estrella.{tabla} ({cols_sql})"
                )
            cur.execute(f"SELECT COUNT(*) FROM estrella.{tabla}")
            filas = cur.fetchone()[0]
            conn.commit()
            print(f"  estrella.{tabla}: {filas:,} filas e {len(indices)} índices (OK)")

        cur.close()
        conn.close()
        print("\nTablas resumen creadas correctamente.")
    except Exception as e:
        conn.rollback()
        cur.close()
        conn.close()
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
