# Biblioteca personal (Flask + KeyDB)

## Ejecutar
1. Inicia KeyDB (ej. `docker run -p 6379:6379 eqalpha/keydb`).
2. Crea el entorno e instala dependencias:
   ```
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Ajusta `.env` con tus credenciales.
4. `python app.py` → abre http://127.0.0.1:5000

## Estructura
```
app.py          rutas y configuración de Flask
libros.py       lógica y acceso a KeyDB
config.py       lectura del .env
templates/      vistas Jinja2
static/         CSS
```
Claves en KeyDB: `libro:<uuid>` (hash) y `libros:ids` (set índice).
