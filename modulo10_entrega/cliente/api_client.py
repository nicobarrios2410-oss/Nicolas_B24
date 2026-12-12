"""Cliente HTTP de la API REST. Es la ÚNICA parte de la app que habla con la API."""
import requests
from flask import current_app


class ApiError(Exception):
    """Error al consultar la API (red, código HTTP o respuesta inválida)."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.message = message
        self.status = status


def _request(method, path, **kwargs):
    base = current_app.config["API_BASE_URL"].rstrip("/")
    headers = {"Accept": "application/json"}
    api_key = current_app.config.get("API_KEY")
    if api_key:
        headers["X-API-Key"] = api_key

    try:
        resp = requests.request(
            method, f"{base}{path}", headers=headers,
            timeout=current_app.config["API_TIMEOUT"], **kwargs,
        )
    except requests.exceptions.ConnectionError:
        raise ApiError("No se pudo conectar con la API. ¿Está encendida?")
    except requests.exceptions.Timeout:
        raise ApiError("La API tardó demasiado en responder.")
    except requests.exceptions.RequestException as exc:
        raise ApiError(f"Error de red al consultar la API: {exc}")

    if resp.status_code == 204:  # éxito sin contenido (DELETE)
        return None

    try:
        data = resp.json()
    except ValueError:
        raise ApiError(f"La API devolvió una respuesta inválida (código {resp.status_code}).",
                       resp.status_code)

    if not resp.ok:
        message = data.get("error") if isinstance(data, dict) else None
        details = data.get("detalles") if isinstance(data, dict) else None
        if details:
            message = f"{message or 'Error'} " + " ".join(details)
        raise ApiError(message or f"La API respondió con el código {resp.status_code}.",
                       resp.status_code)
    return data


def list_books():
    data = _request("GET", "/books")
    if not isinstance(data, list):
        raise ApiError("La API devolvió un formato inesperado al listar los libros.")
    return data


def get_book(book_id):
    data = _request("GET", f"/books/{book_id}")
    if not isinstance(data, dict):
        raise ApiError("La API devolvió un formato inesperado para el libro.")
    return data


def create_book(title, author="", email=""):
    return _request("POST", "/books", json={"title": title, "author": author, "email": email})


def update_book(book_id, title, author="", email=""):
    return _request("PUT", f"/books/{book_id}",
                    json={"title": title, "author": author, "email": email})


def delete_book(book_id):
    return _request("DELETE", f"/books/{book_id}")
