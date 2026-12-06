"""Aplicación web de biblioteca personal (Flask + KeyDB)."""
import redis
from flask import Flask, abort, flash, redirect, render_template, request, url_for

import libros
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

CAMPOS_BUSQUEDA = {"todos": "Todos", "titulo": "Título", "autor": "Autor", "genero": "Género"}


@app.errorhandler(redis.exceptions.RedisError)
def error_keydb(_):
    return render_template("error.html",
                           mensaje="No se pudo conectar con KeyDB. Revisa que el servidor esté activo y las credenciales del .env."), 503


@app.route("/")
def index():
    q = request.args.get("q", "")
    campo = request.args.get("campo", "todos")
    estado = request.args.get("estado", "")
    if campo not in CAMPOS_BUSQUEDA:
        campo = "todos"
    lista = libros.buscar(q, campo, estado)
    return render_template("index.html", libros=lista, q=q, campo=campo, estado=estado,
                           campos=CAMPOS_BUSQUEDA, estados=libros.ESTADOS,
                           total=len(libros.listar()))


@app.route("/libros/nuevo", methods=["GET", "POST"])
def nuevo():
    datos = {"titulo": "", "autor": "", "genero": "", "estado": libros.ESTADOS[0]}
    if request.method == "POST":
        datos, errores = libros.validar(request.form)
        if errores:
            for e in errores:
                flash(e, "danger")
        else:
            libros.agregar(datos)
            flash(f"«{datos['titulo']}» se agregó a tu biblioteca.", "success")
            return redirect(url_for("index"))
    return render_template("form.html", libro=datos, estados=libros.ESTADOS, editando=False)


@app.route("/libros/<libro_id>/editar", methods=["GET", "POST"])
def editar(libro_id):
    libro = libros.obtener(libro_id)
    if libro is None:
        abort(404)
    if request.method == "POST":
        datos, errores = libros.validar(request.form, excluir_id=libro_id)
        if errores:
            for e in errores:
                flash(e, "danger")
            libro = {**libro, **datos}
        else:
            libros.actualizar(libro_id, datos)
            flash(f"«{datos['titulo']}» se actualizó correctamente.", "success")
            return redirect(url_for("index"))
    return render_template("form.html", libro=libro, estados=libros.ESTADOS, editando=True)


@app.route("/libros/<libro_id>/eliminar", methods=["POST"])
def eliminar(libro_id):
    libro = libros.obtener(libro_id)
    if libro and libros.eliminar(libro_id):
        flash(f"«{libro['titulo']}» se eliminó.", "success")
    else:
        flash("Ese libro ya no existe.", "danger")
    return redirect(url_for("index"))


@app.errorhandler(404)
def no_encontrado(_):
    return render_template("error.html", mensaje="No encontramos esa página o ese libro."), 404


if __name__ == "__main__":
    app.run(debug=Config.DEBUG)
