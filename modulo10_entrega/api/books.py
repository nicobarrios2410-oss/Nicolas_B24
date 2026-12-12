"""Endpoints /books de la API REST."""
import re

from flask import Blueprint, jsonify, request, url_for

from auth import check_api_key
from db import get_db

bp = Blueprint("books", __name__, url_prefix="/books")
bp.before_request(check_api_key)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def book_to_dict(row):
    return {key: row[key] for key in ("id", "title", "author", "email")}


def find_book(book_id):
    return get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()


def not_found():
    return jsonify(error="Libro no encontrado."), 404


def validate(payload, current=None):
    """Valida el JSON recibido. Devuelve (datos, lista_de_errores).

    Si se pasa `current` (PUT), los campos omitidos conservan su valor actual.
    """
    if not isinstance(payload, dict):
        return None, ["El cuerpo de la petición debe ser un objeto JSON."]

    errors = []

    def text(field, max_len, required=False):
        default = current[field] if current else ""
        value = payload.get(field, default)
        if value is None:
            value = ""
        if not isinstance(value, str):
            errors.append(f"'{field}' debe ser texto.")
            return ""
        value = value.strip()
        if required and not value:
            errors.append(f"'{field}' es obligatorio.")
        if len(value) > max_len:
            errors.append(f"'{field}' no puede superar {max_len} caracteres.")
        return value

    data = {
        "title": text("title", 200, required=True),
        "author": text("author", 200),
        "email": text("email", 254),
    }
    if data["email"] and not EMAIL_RE.match(data["email"]):
        errors.append("'email' no tiene un formato válido.")
    return data, errors


def bad_request(errors):
    return jsonify(error="Datos inválidos.", detalles=errors), 400


@bp.get("")
def list_books():
    rows = get_db().execute("SELECT * FROM books ORDER BY id DESC").fetchall()
    return jsonify([book_to_dict(r) for r in rows]), 200


@bp.get("/<int:book_id>")
def get_book(book_id):
    row = find_book(book_id)
    if row is None:
        return not_found()
    return jsonify(book_to_dict(row)), 200


@bp.post("")
def create_book():
    data, errors = validate(request.get_json(silent=True))
    if errors:
        return bad_request(errors)
    db = get_db()
    cursor = db.execute(
        "INSERT INTO books (title, author, email) VALUES (?, ?, ?)",
        (data["title"], data["author"], data["email"]),
    )
    db.commit()
    row = find_book(cursor.lastrowid)
    location = url_for("books.get_book", book_id=row["id"])
    return jsonify(book_to_dict(row)), 201, {"Location": location}


@bp.put("/<int:book_id>")
def update_book(book_id):
    row = find_book(book_id)
    if row is None:
        return not_found()
    data, errors = validate(request.get_json(silent=True), current=row)
    if errors:
        return bad_request(errors)
    db = get_db()
    db.execute(
        "UPDATE books SET title = ?, author = ?, email = ? WHERE id = ?",
        (data["title"], data["author"], data["email"], book_id),
    )
    db.commit()
    return jsonify(book_to_dict(find_book(book_id))), 200


@bp.delete("/<int:book_id>")
def delete_book(book_id):
    if find_book(book_id) is None:
        return not_found()
    db = get_db()
    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()
    return "", 204
