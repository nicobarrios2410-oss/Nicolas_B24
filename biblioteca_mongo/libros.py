"""Operaciones sobre la colección de libros en MongoDB.

Estructura de cada documento:
{
    "_id": ObjectId(...),          # generado por MongoDB
    "titulo": "Cien años de soledad",
    "autor": "Gabriel García Márquez",
    "genero": "Novela",
    "estado": "Pendiente",         # Pendiente | Leyendo | Leído
    "fecha_registro": datetime
}
"""

import re
from datetime import datetime

from pymongo.errors import PyMongoError

CAMPOS_TEXTO = ("titulo", "autor", "genero")
ESTADOS_VALIDOS = ("Pendiente", "Leyendo", "Leído")


# ---------------------------------------------------------------------------
# Validaciones
# ---------------------------------------------------------------------------
def normalizar_estado(valor):
    """Convierte lo que escribe el usuario al estado oficial (o None si no existe)."""
    equivalencias = {
        "pendiente": "Pendiente",
        "leyendo": "Leyendo",
        "leido": "Leído",
        "leído": "Leído",
    }
    return equivalencias.get(str(valor).strip().lower())


def validar_documento(doc):
    """Valida la estructura de un libro. Devuelve una lista de errores (vacía si es válido)."""
    errores = []
    if not isinstance(doc, dict):
        return ["El documento no es un diccionario/objeto JSON."]

    for campo in CAMPOS_TEXTO:
        valor = doc.get(campo)
        if valor is None:
            errores.append(f"Falta el campo obligatorio '{campo}'.")
        elif not isinstance(valor, str) or not valor.strip():
            errores.append(f"El campo '{campo}' debe ser un texto no vacío.")

    if "estado" not in doc:
        errores.append("Falta el campo obligatorio 'estado'.")
    elif doc["estado"] not in ESTADOS_VALIDOS:
        errores.append(f"El estado debe ser uno de: {', '.join(ESTADOS_VALIDOS)}.")

    return errores


def _mostrar_errores(errores):
    print("[ERROR] Documento mal estructurado:")
    for e in errores:
        print(f"  - {e}")


# ---------------------------------------------------------------------------
# Entrada de datos
# ---------------------------------------------------------------------------
def pedir_texto(mensaje, obligatorio=True, actual=None):
    """Pide un texto. Si 'actual' tiene valor, Enter lo conserva (útil al actualizar)."""
    while True:
        sufijo = f" [{actual}]" if actual is not None else ""
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if not valor and actual is not None:
            return actual
        if valor or not obligatorio:
            return valor
        print("  Este campo no puede estar vacío.")


def pedir_estado(actual=None):
    """Pide el estado de lectura y lo valida."""
    opciones = "/".join(ESTADOS_VALIDOS)
    while True:
        sufijo = f" [{actual}]" if actual is not None else ""
        valor = input(f"Estado de lectura ({opciones}){sufijo}: ").strip()
        if not valor and actual is not None:
            return actual
        estado = normalizar_estado(valor)
        if estado:
            return estado
        print(f"  Estado inválido. Usa: {opciones}.")


# ---------------------------------------------------------------------------
# Presentación
# ---------------------------------------------------------------------------
def _formatear(libro, numero=None):
    """Devuelve una línea legible; tolera documentos incompletos guardados fuera de la app."""
    prefijo = f"{numero:>3}. " if numero is not None else ""
    return (
        f"{prefijo}{libro.get('titulo', '(sin título)')} | "
        f"{libro.get('autor', '(sin autor)')} | "
        f"{libro.get('genero', '(sin género)')} | "
        f"{libro.get('estado', '(sin estado)')}"
    )


def _imprimir_lista(libros):
    print(f"\n  #  Título | Autor | Género | Estado")
    print("  " + "-" * 60)
    for i, libro in enumerate(libros, start=1):
        print(_formatear(libro, i))
        if validar_documento(libro):
            print("       [AVISO] Este documento está incompleto o mal estructurado.")


def _seleccionar_libro(coleccion):
    """Muestra todos los libros numerados y devuelve el elegido (o None)."""
    libros = list(coleccion.find().sort("titulo", 1))
    if not libros:
        print("\nNo hay libros registrados todavía.")
        return None
    _imprimir_lista(libros)
    while True:
        entrada = input("\nNúmero del libro (Enter para cancelar): ").strip()
        if not entrada:
            print("Operación cancelada.")
            return None
        if entrada.isdigit() and 1 <= int(entrada) <= len(libros):
            return libros[int(entrada) - 1]
        print(f"  Elige un número entre 1 y {len(libros)}.")


# ---------------------------------------------------------------------------
# Operaciones CRUD
# ---------------------------------------------------------------------------
def agregar_libro(coleccion):
    """Inserta un nuevo documento en la colección."""
    print("\n--- Agregar libro ---")
    libro = {
        "titulo": pedir_texto("Título"),
        "autor": pedir_texto("Autor"),
        "genero": pedir_texto("Género"),
        "estado": pedir_estado(),
        "fecha_registro": datetime.now(),
    }

    errores = validar_documento(libro)
    if errores:
        _mostrar_errores(errores)
        return

    try:
        resultado = coleccion.insert_one(libro)
        print(f"\nLibro agregado correctamente (id: {resultado.inserted_id}).")
    except PyMongoError as e:
        print(f"[ERROR] No se pudo guardar el libro: {e}")


def listar_libros(coleccion):
    """Muestra todos los documentos de la colección."""
    print("\n--- Listado de libros ---")
    try:
        libros = list(coleccion.find().sort("titulo", 1))
    except PyMongoError as e:
        print(f"[ERROR] No se pudo leer la colección: {e}")
        return

    if not libros:
        print("No hay libros registrados todavía.")
        return
    _imprimir_lista(libros)
    print(f"\nTotal: {len(libros)} libro(s).")


def actualizar_libro(coleccion):
    """Modifica cualquier campo de un libro; Enter conserva el valor actual."""
    print("\n--- Actualizar libro ---")
    try:
        libro = _seleccionar_libro(coleccion)
        if libro is None:
            return

        print("\nEnter para conservar el valor actual.")
        # Si un campo falta o es inválido (documento dañado), no se ofrece valor actual
        # y se obliga a escribir uno nuevo.
        def _actual(campo):
            valor = libro.get(campo)
            return valor if isinstance(valor, str) and valor.strip() else None

        cambios = {
            "titulo": pedir_texto("Título", actual=_actual("titulo")),
            "autor": pedir_texto("Autor", actual=_actual("autor")),
            "genero": pedir_texto("Género", actual=_actual("genero")),
            "estado": pedir_estado(libro.get("estado") if libro.get("estado") in ESTADOS_VALIDOS else None),
        }

        errores = validar_documento(cambios)
        if errores:
            _mostrar_errores(errores)
            return

        resultado = coleccion.update_one({"_id": libro["_id"]}, {"$set": cambios})
        if resultado.modified_count:
            print("\nLibro actualizado correctamente.")
        else:
            print("\nNo hubo cambios que guardar.")
    except PyMongoError as e:
        print(f"[ERROR] No se pudo actualizar el libro: {e}")


def eliminar_libro(coleccion):
    """Elimina un documento tras pedir confirmación."""
    print("\n--- Eliminar libro ---")
    try:
        libro = _seleccionar_libro(coleccion)
        if libro is None:
            return

        confirmar = input(f"¿Eliminar '{libro.get('titulo', '(sin título)')}'? (s/n): ").strip().lower()
        if confirmar != "s":
            print("Operación cancelada.")
            return

        resultado = coleccion.delete_one({"_id": libro["_id"]})
        if resultado.deleted_count:
            print("\nLibro eliminado correctamente.")
        else:
            print("\nEl libro ya no existía.")
    except PyMongoError as e:
        print(f"[ERROR] No se pudo eliminar el libro: {e}")


def buscar_libros(coleccion):
    """Busca por título, autor o género con una expresión regular insensible a mayúsculas."""
    print("\n--- Buscar libros ---")
    print("Buscar por: 1) Título  2) Autor  3) Género")
    opciones = {"1": "titulo", "2": "autor", "3": "genero"}
    campo = opciones.get(input("Opción: ").strip())
    if campo is None:
        print("Opción inválida.")
        return

    texto = pedir_texto("Texto a buscar")
    # re.escape evita que caracteres especiales (., *, +) se interpreten como regex
    filtro = {campo: {"$regex": re.escape(texto), "$options": "i"}}

    try:
        libros = list(coleccion.find(filtro).sort("titulo", 1))
    except PyMongoError as e:
        print(f"[ERROR] No se pudo realizar la búsqueda: {e}")
        return

    if not libros:
        print(f"\nNo se encontraron libros con {campo} que contenga '{texto}'.")
        return
    _imprimir_lista(libros)
    print(f"\n{len(libros)} resultado(s).")
