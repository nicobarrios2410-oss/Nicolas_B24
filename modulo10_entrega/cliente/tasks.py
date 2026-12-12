"""Tareas de Celery. No contiene lógica de rutas de Flask."""
import logging
from smtplib import (SMTPAuthenticationError, SMTPException,
                     SMTPRecipientsRefused, SMTPSenderRefused)

from celery import shared_task
from flask_mail import Message

from extensions import mail

log = logging.getLogger(__name__)

# Errores permanentes: reintentar no sirve de nada
PERMANENT_ERRORS = (SMTPAuthenticationError, SMTPRecipientsRefused, SMTPSenderRefused)


@shared_task(bind=True, max_retries=5, acks_late=True, name="tasks.send_email")
def send_email_task(self, subject, recipients, body, html=None):
    msg = Message(subject=subject, recipients=recipients, body=body, html=html)
    try:
        mail.send(msg)
        log.info("Correo enviado a %s: %s", recipients, subject)
    except PERMANENT_ERRORS:
        log.exception("Fallo permanente SMTP (sin reintento) para %s", recipients)
    except (SMTPException, ConnectionError, TimeoutError, OSError) as exc:
        delay = min(2 ** self.request.retries * 10, 300)  # backoff exponencial
        log.warning("Fallo SMTP temporal, reintento en %ss: %s", delay, exc)
        raise self.retry(exc=exc, countdown=delay)
