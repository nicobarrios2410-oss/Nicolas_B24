"""Punto de entrada del worker:  celery -A celery_app.celery worker -l info"""
from app import create_app

flask_app = create_app()
celery = flask_app.extensions["celery"]

import tasks  # noqa: E402,F401  (registra las tareas)
