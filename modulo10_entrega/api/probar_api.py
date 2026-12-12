"""Prueba todos los endpoints de la API y muestra los códigos de estado.

Uso (con la API encendida):   python probar_api.py
"""
import os

import requests
from dotenv import load_dotenv

load_dotenv()
BASE = os.getenv("API_URL", "http://127.0.0.1:5001")
HEADERS = {"X-API-Key": os.getenv("API_KEY", "")}


def paso(titulo, resp, esperado):
    marca = "OK " if resp.status_code == esperado else "FALLO"
    cuerpo = resp.text.strip().replace("\n", " ")[:90] or "(sin contenido)"
    print(f"[{marca}] {titulo:<34} -> {resp.status_code} (esperado {esperado})  {cuerpo}")


def main():
    print(f"Probando la API en {BASE}\n")
    paso("GET /health", requests.get(f"{BASE}/health"), 200)
    paso("GET /books (lista)", requests.get(f"{BASE}/books", headers=HEADERS), 200)

    r = requests.post(f"{BASE}/books", headers=HEADERS,
                      json={"title": "Don Quijote", "author": "Cervantes", "email": "a@b.com"})
    paso("POST /books (válido)", r, 201)
    libro_id = r.json().get("id")

    paso("POST /books (sin título)",
         requests.post(f"{BASE}/books", headers=HEADERS, json={"author": "X"}), 400)
    paso("GET /books/<id>", requests.get(f"{BASE}/books/{libro_id}", headers=HEADERS), 200)
    paso("GET /books/99999 (no existe)", requests.get(f"{BASE}/books/99999", headers=HEADERS), 404)
    paso("PUT /books/<id>",
         requests.put(f"{BASE}/books/{libro_id}", headers=HEADERS,
                      json={"title": "Don Quijote de la Mancha"}), 200)
    paso("PUT /books/99999 (no existe)",
         requests.put(f"{BASE}/books/99999", headers=HEADERS, json={"title": "X"}), 404)
    paso("DELETE /books/<id>", requests.delete(f"{BASE}/books/{libro_id}", headers=HEADERS), 204)
    paso("GET /books/<id> (ya borrado)", requests.get(f"{BASE}/books/{libro_id}", headers=HEADERS), 404)
    if HEADERS["X-API-Key"]:
        paso("GET /books (sin API key)", requests.get(f"{BASE}/books"), 401)


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("No se pudo conectar con la API. ¿Está encendida?")
