"""01_perfilar.py - Carga los 8 CSV de Insumos al esquema crudo de olist.duckdb.

Todas las columnas se cargan como texto, sin corregir nada.
Esquemas creados: crudo, limpio, estrella (limpio y estrella vacíos por ahora).
"""
from pathlib import Path

import duckdb
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
INSUMOS = BASE / "Insumos"
DB_PATH = BASE / "olist.duckdb"

# Archivo CSV -> nombre de tabla en esquema crudo
TABLAS = {
    "olist_orders_dataset.csv": "pedidos",
    "olist_order_items_dataset.csv": "items",
    "olist_order_payments_dataset.csv": "pagos",
    "olist_order_reviews_dataset.csv": "resenas",
    "olist_customers_dataset.csv": "clientes",
    "olist_products_dataset.csv": "productos",
    "olist_sellers_dataset.csv": "vendedores",
    "product_category_name_translation.csv": "traduccion",
}


def leer_csv_texto(nombre_archivo):
    """Lee un CSV con todas las columnas como texto, detectando BOM."""
    ruta = INSUMOS / nombre_archivo
    with open(ruta, "rb") as f:
        bom = f.read(3)
    encoding = "utf-8-sig" if bom == b"\xef\xbb\xbf" else "utf-8"
    df = pd.read_csv(ruta, encoding=encoding, dtype=str, keep_default_na=False)
    return df


def main():
    # Recrear la base desde cero (CREATE OR REPLACE en cada tabla)
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = duckdb.connect(str(DB_PATH))

    con.execute("CREATE SCHEMA IF NOT EXISTS crudo")
    con.execute("CREATE SCHEMA IF NOT EXISTS limpio")
    con.execute("CREATE SCHEMA IF NOT EXISTS estrella")

    for archivo, tabla in TABLAS.items():
        df = leer_csv_texto(archivo)
        con.register("df_temp", df)
        con.execute(f"CREATE OR REPLACE TABLE crudo.{tabla} AS SELECT * FROM df_temp")
        con.unregister("df_temp")
        print(f"crudo.{tabla}: {len(df)} filas x {len(df.columns)} columnas")

    con.close()
    print("Carga al esquema crudo completada.")


if __name__ == "__main__":
    main()
