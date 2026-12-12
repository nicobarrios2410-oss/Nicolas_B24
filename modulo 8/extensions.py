from celery import Celery, Task
from flask import Flask
from flask_mail import Mail

mail = Mail()


def celery_init_app(app: Flask) -> Celery:
    """Crea la instancia de Celery y la liga al contexto de Flask."""

    class FlaskTask(Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery = Celery(app.name, task_cls=FlaskTask)
    celery.config_from_object(app.config["CELERY"])
    celery.set_default()
    app.extensions["celery"] = celery
    return celery
