# Módulo 10 – Biblioteca con API REST

Dos proyectos independientes:

```
modulo10/
├── api/        API REST (Flask + SQLite). Guarda y entrega los libros en JSON.
├── cliente/    App Flask. NO tiene base de datos: todo lo pide a la API con requests.
└── deploy/     Archivos para producción (Gunicorn, Nginx, systemd).
```

## Arquitectura

```
Navegador ──> App Flask (cliente, :5000) ──requests──> API REST (:5001) ──> SQLite
                    └── (opcional) Celery + KeyDB + SMTP: correos de confirmación
```

## Endpoints de la API

| Método | Ruta | Acción | Códigos |
|---|---|---|---|
| GET | `/books` | Lista de libros | 200 |
| GET | `/books/<id>` | Un libro | 200, 404 |
| POST | `/books` | Crear (`title` obligatorio; `author`, `email` opcionales) | 201, 400 |
| PUT | `/books/<id>` | Actualizar (campos omitidos conservan su valor) | 200, 400, 404 |
| DELETE | `/books/<id>` | Eliminar | 204, 404 |
| GET | `/health` | Estado de la API | 200 |

Otros códigos: `401` (API key incorrecta), `405` (método no permitido). Todos los errores se devuelven en JSON.

La autenticación es opcional: si `API_KEY` tiene valor en el `.env` de la API, cada petición debe enviar la cabecera `X-API-Key`. La app cliente la envía automáticamente usando su propio `.env` (ambos deben tener **la misma clave**).

## Cómo ejecutarlo en tu computadora (Windows)

Necesitas **dos terminales**, una por proyecto, cada una con su propio entorno virtual.

### Terminal 1: la API

```powershell
cd api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
flask --app wsgi run --port 5001
```

Déjala encendida.

### Terminal 2: la app cliente

```powershell
cd cliente
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
flask --app wsgi run --port 5000
```

Abre http://127.0.0.1:5000 en el navegador.

### Comprobar la API sola

Con la API encendida, abre una **tercera** terminal, entra a `api`, activa su venv y ejecuta:

```powershell
python probar_api.py
```

Prueba todos los endpoints y muestra los códigos de estado. Úsalo para tus capturas.

## Correos de confirmación (opcional)

Por defecto `EMAILS_ENABLED=False` en `cliente/.env`, así que la app funciona sin Celery, KeyDB ni SMTP. Si quieres los correos del módulo 8, pon `EMAILS_ENABLED=True`, enciende KeyDB (`docker compose up -d keydb` dentro de `cliente`) y el worker (`celery -A celery_app.celery worker -l info --pool=solo`), como en el módulo 8.

## Producción (servidor Linux)

Gunicorn no funciona en Windows de forma nativa; esto se hace en un servidor Linux (o WSL).

1. Copia `api/` a `/srv/biblioteca/api` y `cliente/` a `/srv/biblioteca/cliente`.
2. En cada carpeta: `python3 -m venv venv && venv/bin/pip install -r requirements.txt` y crea el `.env`.
3. En el `.env` del cliente, pon `API_BASE_URL` con la dirección de la API (por ejemplo `http://127.0.0.1:8001` si está en el mismo servidor, o `https://api.biblioteca.example.com` si está en otro).
4. Copia `deploy/*.service` a `/etc/systemd/system/` y ejecuta `sudo systemctl enable --now api-gunicorn cliente-gunicorn`.
5. Copia `deploy/nginx.conf` a la configuración de Nginx, ajusta los nombres de dominio y recarga: `sudo nginx -t && sudo systemctl reload nginx`.

## Manejo de errores en el cliente

`cliente/api_client.py` es el único archivo que habla con la API. Convierte todo problema en un `ApiError` con un mensaje claro: API apagada, tiempo de espera agotado, respuesta que no es JSON, formato inesperado o código HTTP de error (incluyendo los detalles de validación de la API). Las rutas muestran ese mensaje en un aviso rojo.
