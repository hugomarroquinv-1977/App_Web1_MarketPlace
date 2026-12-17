"""05_publicar_supabase.py - Publica el modelo estrella de olist.duckdb en Supabase.

Lee DATABASE_URL de .env con python-dotenv. Si no existe o es un placeholder,
se detiene con un mensaje claro sin mostrar la cadena.
"""
import os
import sys
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
import duckdb
import psycopg2
from psycopg2.extras import execute_values

BASE = Path(__file__).resolve().parent.parent
ENV_PATH = BASE / ".env"
DB_PATH = BASE / "olist.duckdb"

TABLAS = [
    "dim_cliente",
    "dim_producto",
    "dim_vendedor",
    "dim_fecha",
    "dim_pedido",
    "hechos_ventas",
]

# Mapeo de tipos de DuckDB a PostgreSQL por tabla y columna
TIPOS_PG = {
    "dim_cliente": {
        "id_cliente": "TEXT PRIMARY KEY",
        "id_cliente_unico": "TEXT",
        "ciudad": "TEXT",
        "estado": "TEXT",
    },
    "dim_producto": {
        "id_producto": "TEXT PRIMARY KEY",
        "categoria": "TEXT",
        "categoria_ingles": "TEXT",
        "peso_g": "NUMERIC(12,2)",
    },
    "dim_vendedor": {
        "id_vendedor": "TEXT PRIMARY KEY",
        "ciudad": "TEXT",
        "estado": "TEXT",
    },
    "dim_fecha": {
        "fecha": "DATE PRIMARY KEY",
        "anio": "INTEGER",
        "mes": "INTEGER",
        "trimestre": "INTEGER",
        "dia": "INTEGER",
        "dia_semana": "INTEGER",
    },
    "dim_pedido": {
        "id_pedido": "TEXT PRIMARY KEY",
        "estado": "TEXT",
        "tipo_pago_principal": "TEXT",
        "total_pagado": "NUMERIC(12,2)",
        "n_pagos": "INTEGER",
        "calificacion": "INTEGER",
        "dias_entrega": "INTEGER",
        "entrega_tardia": "BOOLEAN",
        "fecha_compra": "DATE",
        "fecha_entrega": "DATE",
        "fecha_estimada": "DATE",
        "fecha_inconsistente": "BOOLEAN",
    },
    "hechos_ventas": {
        "id_pedido": "TEXT",
        "numero_item": "INTEGER",
        "id_cliente": "TEXT",
        "id_producto": "TEXT",
        "id_vendedor": "TEXT",
        "fecha_compra": "DATE",
        "precio": "NUMERIC(12,2)",
        "flete": "NUMERIC(12,2)",
        "total": "NUMERIC(12,2)",
    },
}

# Columnas que son fecha/hora en DuckDB para convertir vacíos a NULL
COL_FECHA = {
    "dim_fecha": ["fecha"],
    "dim_pedido": ["fecha_compra", "fecha_entrega", "fecha_estimada"],
    "hechos_ventas": ["fecha_compra"],
}


def leer_env():
    """Lee DATABASE_URL de .env. Devuelve None si falta o es placeholder."""
    load_dotenv(dotenv_path=ENV_PATH, override=False)
    url = os.getenv("DATABASE_URL")
    if not url or url.strip() == "" or url.strip() == "PEGUE_AQUI_SU_CADENA":
        return None
    return url.strip()


def leer_tablas_duckdb():
    """Lee las 6 tablas del esquema estrella de olist.duckdb (solo lectura)."""
    con = duckdb.connect(str(DB_PATH), read_only=True)
    datos = {}
    for tabla in TABLAS:
        filas = con.execute(f"SELECT * FROM estrella.{tabla}").fetchall()
        columnas = [desc[0] for desc in con.description]
        datos[tabla] = {"columnas": columnas, "filas": filas, "conteo": len(filas)}
    con.close()
    return datos


def valores_a_nulo(valor):
    """Convierte NaN, NaT y strings vacíos en None para PostgreSQL."""
    import math

    if valor is None:
        return None
    if isinstance(valor, float) and (math.isnan(valor) or math.isinf(valor)):
        return None
    if isinstance(valor, str) and valor.strip() == "":
        return None
    return valor


def fila_a_tupla(fila, columnas):
    """Convierte una fila de DuckDB a tupla con valores nulos para PG."""
    return tuple(valores_a_nulo(v) for v in fila)


def publicar_en_supabase(datos, url_db):
    """Conecta a Supabase, crea esquema y tablas, inserta datos."""
    conn = psycopg2.connect(
        url_db, sslmode="require", connect_timeout=15,
        options="-c statement_timeout=0 -c lock_timeout=15000",
    )
    conn.autocommit = False
    cur = conn.cursor()

    try:
        # Crear esquema estrella si no existe
        cur.execute("CREATE SCHEMA IF NOT EXISTS estrella")
        conn.commit()

        comparativa = []

        for tabla in TABLAS:
            cols = datos[tabla]["columnas"]
            filas = datos[tabla]["filas"]
            conteo_duck = datos[tabla]["conteo"]

            defs = []
            for c in cols:
                tipo = TIPOS_PG[tabla].get(c, "TEXT")
                defs.append(f'"{c}" {tipo}')
            columnas_sql = ", ".join(defs)

            # Drop y create
            cur.execute(f'DROP TABLE IF EXISTS estrella."{tabla}"')
            cur.execute(f'CREATE TABLE estrella."{tabla}" ({columnas_sql})')
            conn.commit()

            # Insertar por lotes de 5.000, una sola confirmación por tabla
            placeholders = ", ".join(["%s"] * len(cols))
            columnas_lista = ", ".join([f'"{c}"' for c in cols])
            insert_sql = f'INSERT INTO estrella."{tabla}" ({columnas_lista}) VALUES %s'

            lote = 5000
            insertadas = 0
            for i in range(0, len(filas), lote):
                bloque = filas[i : i + lote]
                valores = [fila_a_tupla(f, cols) for f in bloque]
                execute_values(cur, insert_sql, valores)
                insertadas += len(valores)
                print(f"  {tabla}: {insertadas}/{conteo_duck} filas preparadas")
            conn.commit()
            print(f"  {tabla}: COMMIT OK ({insertadas} filas insertadas)")

            # PK e índices
            if tabla == "hechos_ventas":
                cur.execute(
                    'CREATE INDEX IF NOT EXISTS idx_hechos_fecha_compra ON estrella."hechos_ventas" ("fecha_compra")'
                )
                cur.execute(
                    'CREATE INDEX IF NOT EXISTS idx_hechos_id_pedido ON estrella."hechos_ventas" ("id_pedido")'
                )
                cur.execute(
                    'CREATE INDEX IF NOT EXISTS idx_hechos_id_cliente ON estrella."hechos_ventas" ("id_cliente")'
                )
                cur.execute(
                    'CREATE INDEX IF NOT EXISTS idx_hechos_id_producto ON estrella."hechos_ventas" ("id_producto")'
                )
                cur.execute(
                    'CREATE INDEX IF NOT EXISTS idx_hechos_id_vendedor ON estrella."hechos_ventas" ("id_vendedor")'
                )
                conn.commit()

            # Contar filas en Supabase
            cur.execute(f'SELECT COUNT(*) FROM estrella."{tabla}"')
            conteo_sup = cur.fetchone()[0]
            coincide = conteo_duck == conteo_sup
            comparativa.append((tabla, conteo_duck, conteo_sup, coincide))

        # Comparar suma de precio de hechos_ventas
        con_duck = duckdb.connect(str(DB_PATH), read_only=True)
        s_duck = con_duck.execute("SELECT SUM(precio) FROM estrella.hechos_ventas").fetchone()[0]
        con_duck.close()

        cur.execute('SELECT SUM("precio") FROM estrella."hechos_ventas"')
        s_sup = cur.fetchone()[0]
        coincide_suma = (s_duck is None and s_sup is None) or (
            s_duck is not None and s_sup is not None and abs(float(s_duck) - float(s_sup)) < 0.01
        )

        cur.close()
        conn.close()

        return comparativa, s_duck, s_sup, coincide_suma

    except Exception:
        conn.rollback()
        cur.close()
        conn.close()
        raise


def main():
    print("=== Publicación del modelo estrella a Supabase ===")

    url = leer_env()
    if url is None:
        print(
            "ERROR: No se encontro DATABASE_URL en el archivo .env o la cadena "
            "todavía dice 'PEGUE_AQUI_SU_CADENA'. Edite .env con la cadena real "
            "de Supabase y vuelva a ejecutar."
        )
        sys.exit(1)

    print("Leyendo tablas de olist.duckdb (modo solo lectura)...")
    datos = leer_tablas_duckdb()
    for tabla in TABLAS:
        print(f"  estrella.{tabla}: {datos[tabla]['conteo']:,} filas")

    print("Conectando a Supabase...")
    try:
        comparativa, s_duck, s_sup, coincide_suma = publicar_en_supabase(datos, url)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)

    print("\n=== Comparativa DuckDB vs Supabase ===")
    print(f"{'Tabla':<20} {'DuckDB':>10} {'Supabase':>10} {'Coincide':>10}")
    print("-" * 55)
    todo_ok = True
    for tabla, c_duck, c_sup, coincide in comparativa:
        marca = "SÍ" if coincide else "NO"
        if not coincide:
            todo_ok = False
        print(f"{tabla:<20} {c_duck:>10,} {c_sup:>10,} {marca:>10}")

    print(f"\nSuma precio hechos_ventas: DuckDB={s_duck:,.2f}  Supabase={s_sup:,.2f}  Coincide: {'SÍ' if coincide_suma else 'NO'}")
    if not coincide_suma:
        todo_ok = False

    if todo_ok:
        print("\nPublicación completada con éxito. Todos los datos coinciden.")
    else:
        print("\nERROR: Hay diferencias entre DuckDB y Supabase.")
        sys.exit(1)


if __name__ == "__main__":
    main()
