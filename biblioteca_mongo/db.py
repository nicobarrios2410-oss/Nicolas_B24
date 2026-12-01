"""Conexión a MongoDB para la biblioteca personal.

La cadena de conexión se lee de la variable de entorno MONGO_URI.
Si no existe, se usa una instancia local por defecto.
"""

import os
import sys

from pymongo import MongoClient
from pymongo.errors import ConfigurationError, PyMongoError, ServerSelectionTimeoutError

# Cadena de conexión: local por defecto, o MongoDB Atlas si se define MONGO_URI
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
NOMBRE_BD = os.getenv("MONGO_DB", "biblioteca")
NOMBRE_COLECCION = "libros"


def conectar():
    """Crea el cliente, verifica que el servidor responda y devuelve la colección.

    Si no se puede conectar, muestra un mensaje claro y termina el programa.
    """
    try:
        # timeout corto para no dejar al usuario esperando 30 s si falla
        cliente = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        cliente.admin.command("ping")  # fuerza una conexión real
        return cliente[NOMBRE_BD][NOMBRE_COLECCION]
    except ServerSelectionTimeoutError:
        print("\n[ERROR] No se pudo conectar a MongoDB.")
        print("  - Verifica que el servidor esté en ejecución (local) o que tu IP")
        print("    esté permitida en Atlas (Network Access).")
        print(f"  - Cadena usada: {_ocultar_credenciales(MONGO_URI)}")
    except ConfigurationError as e:
        print(f"\n[ERROR] Cadena de conexión inválida: {e}")
    except PyMongoError as e:
        print(f"\n[ERROR] Error de MongoDB: {e}")
    sys.exit(1)


def _ocultar_credenciales(uri):
    """Evita imprimir usuario y contraseña si la URI es de Atlas."""
    if "@" in uri:
        esquema, resto = uri.split("://", 1)
        return f"{esquema}://***:***@{resto.split('@', 1)[1]}"
    return uri
