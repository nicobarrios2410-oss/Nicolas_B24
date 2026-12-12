import os

from dotenv import load_dotenv

load_dotenv()


def _bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "dev-only")

    # --- API REST (de la que se leen y en la que se escriben los libros) ---
    API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:5001")
    API_KEY = os.getenv("API_KEY", "")
    API_TIMEOUT = float(os.getenv("API_TIMEOUT", 5))  # segundos

    # --- Correos asíncronos (módulo 8) ---
    EMAILS_ENABLED = _bool(os.getenv("EMAILS_ENABLED"), False)

    MAIL_SERVER = os.getenv("MAIL_SERVER", "localhost")
    MAIL_PORT = int(os.getenv("MAIL_PORT", 587))
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_USE_TLS = _bool(os.getenv("MAIL_USE_TLS"), True)
    MAIL_USE_SSL = _bool(os.getenv("MAIL_USE_SSL"), False)
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", os.getenv("MAIL_USERNAME"))
    MAIL_TIMEOUT = 10

    CELERY = dict(
        broker_url=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
        result_backend=os.getenv("CELERY_RESULT_BACKEND"),
        task_ignore_result=os.getenv("CELERY_RESULT_BACKEND") is None,
        broker_connection_retry_on_startup=True,
        broker_transport_options={"socket_connect_timeout": 2, "socket_timeout": 2},
        task_serializer="json",
        accept_content=["json"],
    )
