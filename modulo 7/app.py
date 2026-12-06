"""Biblioteca personal - Flask + Jinja2.

El backend solo prepara datos (consultas, validación, redirecciones).
Todo el HTML se genera en /templates con Jinja2.
"""
import os
import sqlite3
from datetime import date

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, url_for)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "cambia-esta-clave-en-produccion")
os.makedirs(app.instance_path, exist_ok=True)
app.config["DATABASE"] = os.path.join(app.instance_path, "biblioteca.db")


# ---------------------------------------------------------------- Base de datos
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with sqlite3.connect(app.config["DATABASE"]) as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS libros (
                   id     INTEGER PRIMARY KEY AUTOINCREMENT,
                   titulo TEXT NOT NULL,
                   autor  TEXT NOT NULL,
                   anio   INTEGER,
                   genero TEXT,
                   leido  INTEGER NOT NULL DEFAULT 0
               )"""
        )


def obtener_libro_o_404(libro_id):
    libro = get_db().execute("SELECT * FROM libros WHERE id = ?", (libro_id,)).fetchone()
    if libro is None:
        abort(404)
    return libro


# ---------------------------------------------------------------- Validación
def leer_formulario(form):
    """Devuelve (datos, errores) a partir de request.form."""
    datos = {
        "titulo": form.get("titulo", "").strip(),
        "autor": form.get("autor", "").strip(),
        "anio": form.get("anio", "").strip(),
        "genero": form.get("genero", "").strip(),
        "leido": 1 if form.get("leido") else 0,
    }
    errores = []
    if not datos["titulo"]:
        errores.append("El título es obligatorio.")
    if not datos["autor"]:
        errores.append("El autor es obligatorio.")
    if datos["anio"]:
        if not datos["anio"].isdigit() or not (0 < int(datos["anio"]) <= date.today().year):
            errores.append("El año debe ser un número válido, no posterior al año actual.")
    return datos, errores


# ---------------------------------------------------------------- Contexto global
@app.context_processor
def inyectar_globales():
    return {"anio_actual": date.today().year}


# ---------------------------------------------------------------- Rutas
@app.route("/")
def index():
    libros = get_db().execute("SELECT * FROM libros ORDER BY titulo COLLATE NOCASE").fetchall()
    return render_template("index.html", libros=libros)


@app.route("/libros/nuevo", methods=["GET", "POST"])
def nuevo():
    libro = None
    if request.method == "POST":
        libro, errores = leer_formulario(request.form)
        if errores:
            for e in errores:
                flash(e, "error")
        else:
            get_db().execute(
                "INSERT INTO libros (titulo, autor, anio, genero, leido) VALUES (?, ?, ?, ?, ?)",
                (libro["titulo"], libro["autor"], libro["anio"] or None,
                 libro["genero"] or None, libro["leido"]),
            )
            get_db().commit()
            flash(f"«{libro['titulo']}» se agregó a tu biblioteca.", "exito")
            return redirect(url_for("index"))
    return render_template("formulario.html", libro=libro, editando=False)


@app.route("/libros/<int:libro_id>/editar", methods=["GET", "POST"])
def editar(libro_id):
    libro = obtener_libro_o_404(libro_id)
    if request.method == "POST":
        datos, errores = leer_formulario(request.form)
        if errores:
            for e in errores:
                flash(e, "error")
            libro = {**datos, "id": libro_id}  # conserva lo que escribió el usuario
        else:
            get_db().execute(
                "UPDATE libros SET titulo=?, autor=?, anio=?, genero=?, leido=? WHERE id=?",
                (datos["titulo"], datos["autor"], datos["anio"] or None,
                 datos["genero"] or None, datos["leido"], libro_id),
            )
            get_db().commit()
            flash(f"«{datos['titulo']}» se actualizó correctamente.", "exito")
            return redirect(url_for("index"))
    return render_template("formulario.html", libro=libro, editando=True)


@app.route("/libros/<int:libro_id>/eliminar", methods=["GET", "POST"])
def eliminar(libro_id):
    libro = obtener_libro_o_404(libro_id)
    if request.method == "POST":
        get_db().execute("DELETE FROM libros WHERE id = ?", (libro_id,))
        get_db().commit()
        flash(f"«{libro['titulo']}» se eliminó de tu biblioteca.", "info")
        return redirect(url_for("index"))
    return render_template("eliminar.html", libro=libro)


@app.route("/buscar")
def buscar():
    q = request.args.get("q", "").strip()
    resultados = None  # None = aún no se ha buscado
    if q:
        patron = f"%{q}%"
        resultados = get_db().execute(
            """SELECT * FROM libros
               WHERE titulo LIKE ? OR autor LIKE ? OR genero LIKE ?
               ORDER BY titulo COLLATE NOCASE""",
            (patron, patron, patron),
        ).fetchall()
    return render_template("buscar.html", q=q, resultados=resultados)


@app.errorhandler(404)
def no_encontrado(_e):
    return render_template("404.html"), 404


init_db()

if __name__ == "__main__":
    app.run(debug=True)
