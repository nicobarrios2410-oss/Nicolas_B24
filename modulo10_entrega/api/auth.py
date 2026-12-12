"""Autenticación opcional por clave de API (cabecera X-API-Key)."""
import hmac

from flask import current_app, jsonify, request


def check_api_key():
    """Se ejecuta antes de cada petición a /books. Devuelve 401 si la clave falla."""
    expected = current_app.config.get("API_KEY")
    if not expected:  # autenticación desactivada
        return None
    provided = request.headers.get("X-API-Key", "")
    if not hmac.compare_digest(provided, expected):
        return jsonify(error="API key inválida o ausente."), 401
    return None
