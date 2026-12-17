"""Punto de entrada para Vercel serverless.

Importa create_app desde tablero.app y expone la variable `app`
para que Vercel la use como handler serverless.
"""
import sys
from pathlib import Path

# Asegurar que la carpeta tablero esté en la ruta de Python
TABLERO_DIR = Path(__file__).resolve().parent.parent
if str(TABLERO_DIR) not in sys.path:
    sys.path.insert(0, str(TABLERO_DIR))

from app import create_app

app = create_app()
