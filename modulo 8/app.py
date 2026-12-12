import logging

from flask import Flask

from config import Config
from extensions import celery_init_app, mail


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config.setdefault("DATABASE", "biblioteca.db")
    logging.basicConfig(level=logging.INFO)

    mail.init_app(app)
    celery_init_app(app)

    import db
    app.teardown_appcontext(db.close_db)
    with app.app_context():
        db.init_db()

    from routes import bp
    app.register_blueprint(bp)

    return app