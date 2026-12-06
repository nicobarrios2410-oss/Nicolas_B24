"""Lógica de negocio: acceso a KeyDB (compatible con redis-py).

Modelo de datos:
  libro:<uuid>   -> hash {titulo, autor, genero, estado, creado}
  libros:ids     -> set con los ids de todos los libros
"""
import uuid
from datetime import datetime

import redis

from config import Config

ESTADOS = ["Por leer", "Leyendo", "Leído"]
INDICE = "libros:ids"


def conectar():
    return redis.Redis(
        host=Config.KEYDB_HOST,
        port=Config.KEYDB_PORT,
        db=Config.KEYDB_DB,
        password=Config.KEYDB_PASSWORD,
        decode_responses=True,
    )


db = conectar()


def _clave(libro_id):
    return f"libro:{libro_id}"


def _normalizar(texto):
    return " ".join((texto or "").split())


def validar(datos, excluir_id=None):
    """Devuelve (datos_limpios, lista_de_errores)."""
    limpio = {
        "titulo": _normalizar(datos.get("titulo")),
        "autor": _normalizar(datos.get("autor")),
        "genero": _normalizar(datos.get("genero")),
        "estado": _normalizar(datos.get("estado")),
    }
    errores = []
    for campo in ("titulo", "autor", "genero"):
        if not limpio[campo]:
            errores.append(f"El campo «{campo}» es obligatorio.")
        elif len(limpio[campo]) > 120:
            errores.append(f"El campo «{campo}» no puede superar 120 caracteres.")
    if limpio["estado"] not in ESTADOS:
        errores.append("Selecciona un estado de lectura válido.")

    if not errores:
        for otro in listar():
            if otro["id"] == excluir_id:
                continue
            if (otro["titulo"].lower() == limpio["titulo"].lower()
                    and otro["autor"].lower() == limpio["autor"].lower()):
                errores.append("Ya existe un libro con ese título y autor.")
                break
    return limpio, errores


def agregar(datos):
    libro_id = uuid.uuid4().hex
    pipe = db.pipeline()
    pipe.hset(_clave(libro_id), mapping={**datos, "creado": datetime.now().isoformat()})
    pipe.sadd(INDICE, libro_id)
    pipe.execute()
    return libro_id


def obtener(libro_id):
    datos = db.hgetall(_clave(libro_id))
    if not datos:
        return None
    datos["id"] = libro_id
    return datos


def actualizar(libro_id, datos):
    if not db.exists(_clave(libro_id)):
        return False
    db.hset(_clave(libro_id), mapping=datos)
    return True


def eliminar(libro_id):
    pipe = db.pipeline()
    pipe.delete(_clave(libro_id))
    pipe.srem(INDICE, libro_id)
    borrados = pipe.execute()[0]
    return borrados > 0


def listar():
    ids = db.smembers(INDICE)
    pipe = db.pipeline()
    for i in ids:
        pipe.hgetall(_clave(i))
    libros = []
    for i, datos in zip(ids, pipe.execute()):
        if datos:
            datos["id"] = i
            libros.append(datos)
    return sorted(libros, key=lambda l: l["titulo"].lower())


def buscar(texto="", campo="todos", estado=""):
    """Filtra por título, autor o género (o todos) y opcionalmente por estado."""
    texto = texto.strip().lower()
    resultado = []
    for libro in listar():
        if estado and libro["estado"] != estado:
            continue
        if texto:
            campos = ["titulo", "autor", "genero"] if campo == "todos" else [campo]
            if not any(texto in libro[c].lower() for c in campos):
                continue
        resultado.append(libro)
    return resultado
