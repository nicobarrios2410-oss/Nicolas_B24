"""Capa de aplicación: arma el contenido y encola la tarea (módulo 8)."""
import logging
import re

from flask import current_app
from kombu.exceptions import OperationalError

from tasks import send_email_task

log = logging.getLogger(__name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _enqueue(subject, recipient, body, html=None):
    """True = encolado, False = falló, None = los correos están desactivados."""
    if not current_app.config.get("EMAILS_ENABLED", False):
        return None
    if not recipient or not EMAIL_RE.match(recipient):
        log.warning("Correo inválido, no se envía: %r", recipient)
        return False
    try:
        send_email_task.delay(subject, [recipient], body, html)
        return True
    except (OperationalError, ConnectionError, OSError):
        log.exception("No se pudo encolar el correo (¿KeyDB caído?)")
        return False


def notify_book_added(user_email, title, author=""):
    body = f"Hola,\n\nSe agregó el libro «{title}»" + (f" de {author}" if author else "") + \
           " a tu biblioteca personal.\n"
    html = f"<p>Hola,</p><p>Se agregó el libro <b>{title}</b>" + \
           (f" de {author}" if author else "") + " a tu biblioteca personal.</p>"
    return _enqueue(f"Libro agregado: {title}", user_email, body, html)


def notify_book_deleted(user_email, title):
    body = f"Hola,\n\nSe eliminó el libro «{title}» de tu biblioteca personal.\n"
    html = f"<p>Hola,</p><p>Se eliminó el libro <b>{title}</b> de tu biblioteca personal.</p>"
    return _enqueue(f"Libro eliminado: {title}", user_email, body, html)
