from flask import Blueprint, flash, get_flashed_messages, redirect, render_template, request, url_for

from api_client import ApiError, create_book, delete_book, get_book, list_books, update_book
from emails import notify_book_added, notify_book_deleted

bp = Blueprint("books", __name__)


def _form():
    return (
        request.form.get("title", "").strip(),
        request.form.get("author", "").strip(),
        request.form.get("email", "").strip(),
    )


def _email_note(sender, email, *args):
    """Encola el correo (si hay dirección) y devuelve un texto para el aviso."""
    if not email:
        return ""
    result = sender(email, *args)
    if result is True:
        return " Te enviamos un correo de confirmación."
    if result is False:
        return " (No se pudo programar el correo de confirmación.)"
    return ""  # correos desactivados


@bp.get("/")
def index():
    messages = get_flashed_messages(with_categories=True)
    try:
        books = list_books()
    except ApiError as exc:
        books = []
        # evita repetir un error que ya viene de la acción anterior
        if not any(exc.message in text for _, text in messages):
            messages.append(("error", exc.message))
    return render_template("index.html", books=books, messages=messages)


@bp.post("/libros")
def add_book():
    title, author, email = _form()
    if not title:
        flash("El título es obligatorio.", "error")
        return redirect(url_for("books.index"))
    try:
        create_book(title, author, email)
    except ApiError as exc:
        flash(f"No se pudo agregar el libro: {exc.message}", "error")
        return redirect(url_for("books.index"))
    flash("Libro agregado." + _email_note(notify_book_added, email, title, author), "success")
    return redirect(url_for("books.index"))


@bp.get("/libros/<int:book_id>/editar")
def edit_form(book_id):
    try:
        book = get_book(book_id)
    except ApiError as exc:
        flash(exc.message, "error")
        return redirect(url_for("books.index"))
    return render_template("edit.html", book=book)


@bp.post("/libros/<int:book_id>/editar")
def edit_book(book_id):
    title, author, email = _form()
    if not title:
        flash("El título es obligatorio.", "error")
        return redirect(url_for("books.edit_form", book_id=book_id))
    try:
        update_book(book_id, title, author, email)
    except ApiError as exc:
        flash(f"No se pudo actualizar el libro: {exc.message}", "error")
        return redirect(url_for("books.edit_form", book_id=book_id))
    flash("Libro actualizado.", "success")
    return redirect(url_for("books.index"))


@bp.post("/libros/<int:book_id>/eliminar")
def remove_book(book_id):
    try:
        book = get_book(book_id)  # se lee antes para conocer el título y el correo
        delete_book(book_id)
    except ApiError as exc:
        flash(f"No se pudo eliminar el libro: {exc.message}", "error")
        return redirect(url_for("books.index"))
    flash("Libro eliminado." + _email_note(notify_book_deleted, book.get("email"),
                                           book.get("title", "")), "success")
    return redirect(url_for("books.index"))
