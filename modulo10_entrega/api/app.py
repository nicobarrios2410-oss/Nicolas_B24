from flask import Flask, jsonify

import db
from config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.url_map.strict_slashes = False  # /books y /books/ funcionan igual

    app.teardown_appcontext(db.close_db)
    with app.app_context():
        db.init_db()

    from books import bp
    app.register_blueprint(bp)

    @app.get("/health")
    def health():
        return jsonify(status="ok"), 200

    # Todos los errores se devuelven en JSON
    @app.errorhandler(404)
    def handle_404(e):
        return jsonify(error="Recurso no encontrado."), 404

    @app.errorhandler(405)
    def handle_405(e):
        return jsonify(error="Método no permitido."), 405

    @app.errorhandler(500)
    def handle_500(e):
        return jsonify(error="Error interno del servidor."), 500

    return app
