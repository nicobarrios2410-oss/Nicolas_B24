from flask import Blueprint, flash, redirect, render_template, request, url_for

from db import get_db
from emails import notify_book_added, notify_book_deleted

bp = Blueprint("books", __name__)


@bp.get("/")
def index():
    books = get_db().execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    return render_template("index.html", books=books)


@bp.post("/libros")
def add_book():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    email = request.form.get("email", "").strip()

    if not title or not email:
        flash("Título y correo son obligatorios.", "error")
        return redirect(url_for("books.index"))

    db = get_db()
    db.execute("INSERT INTO books (title, author, email) VALUES (?, ?, ?)",
               (title, author, email))
    db.commit()

    if notify_book_added(email, title, author):
        flash("Libro agregado. Recibirás un correo de confirmación.", "success")
    else:
        flash("Libro agregado, pero no se pudo programar el correo.", "warning")
    return redirect(url_for("books.index"))


@bp.post("/libros/<int:book_id>/eliminar")
def delete_book(book_id):
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if book is None:
        flash("Ese libro no existe.", "error")
        return redirect(url_for("books.index"))

    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()

    if notify_book_deleted(book["email"], book["title"]):
        flash("Libro eliminado. Recibirás un correo de confirmación.", "success")
    else:
        flash("Libro eliminado, pero no se pudo programar el correo.", "warning")
    return redirect(url_for("books.index"))