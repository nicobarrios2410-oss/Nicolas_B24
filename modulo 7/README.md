# Mi biblioteca (Flask + Jinja2)

## Ejecutar
    python -m venv venv
    source venv/bin/activate        # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    python app.py                   # http://127.0.0.1:5000

## Estructura
    app.py                      rutas, validación y base de datos (SQLite)
    templates/base.html         layout general: navegación, mensajes flash, pie
    templates/index.html        listado (for / if)
    templates/formulario.html   agregar y editar (misma plantilla)
    templates/eliminar.html     confirmación previa
    templates/buscar.html       resultados dinámicos
    templates/_tabla_libros.html  fragmento reutilizado con {% include %}
    templates/404.html
    static/css, static/js
