"""Fábrica de la aplicación Flask del tablero analítico."""
from flask import Flask
from .controllers import routes


def create_app():
    """Crea y configura la aplicación Flask."""
    app = Flask(
        __name__,
        template_folder="views/templates",
        static_folder="static",
    )
    app.register_blueprint(routes.bp)
    return app
