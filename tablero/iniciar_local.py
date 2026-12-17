"""Inicia el tablero analítico en http://localhost:5000.

Uso: uv run tablero/iniciar_local.py
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
