"""Conexión a Supabase para el tablero analítico.

Lee DATABASE_URL con python-dotenv (busca .env en la raíz del proyecto si existe;
en Vercel la variable viene del entorno). Usa sslmode=require y cierra siempre.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
import psycopg2

BASE = Path(__file__).resolve().parents[3]  # raíz del proyecto (tablero/app/models -> raíz)
_ENV_CARGADO = False


def get_conexion():
    """Abre una conexión de solo lectura a Supabase.

    Retorna una conexión psycopg2. El llamador es responsable de cerrarla
    con conn.close() tras terminar su uso.
    """
    global _ENV_CARGADO
    if not _ENV_CARGADO:
        env_path = BASE / ".env"
        if env_path.exists():
            load_dotenv(dotenv_path=str(env_path), override=False)
        _ENV_CARGADO = True

    database_url = os.getenv("DATABASE_URL")
    if not database_url or database_url.strip() == "":
        raise RuntimeError("DATABASE_URL no está definida en el entorno ni en .env")

    conn = psycopg2.connect(database_url.strip(), sslmode="require")
    conn.autocommit = False
    return conn
