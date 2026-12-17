"""Rutas de Flask para el tablero analítico."""
from flask import Blueprint, jsonify, render_template, request
from ..models import consultas

bp = Blueprint("routes", __name__)


@bp.route("/")
def index():
    """Página principal del tablero."""
    return render_template("index.html")


@bp.route("/api/filtros")
def filtros():
    """Años y estados disponibles para los filtros."""
    try:
        datos = consultas.filtros_disponibles()
        return jsonify(datos)
    except Exception as e:
        return jsonify({"error": f"No se pudieron obtener los filtros: {str(e)}"}), 500


@bp.route("/api/datos")
def datos():
    """Todos los indicadores y respuestas a las 7 preguntas en un solo JSON."""
    anio = request.args.get("anio", default=None, type=str)
    estado = request.args.get("estado", default=None, type=str)

    try:
        resultado = consultas.obtener_datos(anio, estado)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"error": f"Error al obtener datos: {str(e)}"}), 500


@bp.route("/salud")
def salud():
    """Verifica si la conexión a Supabase funciona."""
    from ..models.db import get_conexion
    conn = None
    try:
        conn = get_conexion()
        cur = conn.cursor()
        cur.execute("SELECT 1")
        cur.close()
        return jsonify({"salud": "ok"})
    except Exception as e:
        return jsonify({"salud": "error", "detalle": "No se pudo conectar a la base de datos"}), 500
    finally:
        if conn is not None:
            conn.close()
