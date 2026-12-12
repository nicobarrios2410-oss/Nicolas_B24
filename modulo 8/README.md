# Biblioteca personal – correos asíncronos (Celery + KeyDB)

## Arquitectura
Flask (rutas) → `emails.py` (arma contenido, valida) → `tasks.py` (Celery) → KeyDB (broker) → worker → SMTP.

| Archivo | Responsabilidad |
|---|---|
| `app.py` | Factory de Flask; inicializa Mail y Celery |
| `extensions.py` | `mail` y `celery_init_app` (tareas con contexto de Flask) |
| `tasks.py` | Tarea `send_email_task` con reintentos |
| `emails.py` | Plantillas de correo y encolado (`.delay`) con manejo de errores |
| `celery_app.py` | Entrada del worker |
| `routes.py` | Ejemplo de integración en agregar/eliminar libro |

## Puesta en marcha (desarrollo)
```bash
pip install -r requirements.txt
cp .env.example .env            # edita SMTP
docker compose up -d keydb      # broker
celery -A celery_app.celery worker -l info     # terminal 1
flask --app wsgi run --debug                   # terminal 2
```
Prueba rápida SMTP local: `python -m aiosmtpd -n -l localhost:1025` y `MAIL_SERVER=localhost`, `MAIL_PORT=1025`, `MAIL_USE_TLS=False`.

## Producción
- Gunicorn: `gunicorn -w 3 -b 127.0.0.1:8000 wsgi:app` (`deploy/gunicorn.service`)
- Nginx como proxy inverso: `deploy/nginx.conf`
- Worker como servicio aparte: `deploy/celery-worker.service`
- Gunicorn y el worker son procesos independientes; ambos leen el mismo `.env`.

## Manejo de errores
- Email inválido → no se encola, se registra en logs.
- KeyDB caído → `.delay` falla en 2 s (timeouts) y la app responde igual, avisando al usuario.
- SMTP temporal (timeout, conexión) → reintentos con backoff exponencial (máx. 5).
- SMTP permanente (credenciales, destinatario rechazado) → se registra y no se reintenta.
