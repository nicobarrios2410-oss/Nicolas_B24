"""Biblioteca personal - aplicación de consola con MongoDB (pymongo)."""

from db import conectar
from libros import (
    actualizar_libro,
    agregar_libro,
    buscar_libros,
    eliminar_libro,
    listar_libros,
)

MENU = """
==============================
   BIBLIOTECA PERSONAL (MongoDB)
==============================
1. Agregar libro
2. Actualizar libro
3. Eliminar libro
4. Ver listado de libros
5. Buscar libros
6. Salir
"""


def main():
    coleccion = conectar()  # termina el programa con un mensaje claro si falla
    print("Conexión a MongoDB exitosa.")

    acciones = {
        "1": agregar_libro,
        "2": actualizar_libro,
        "3": eliminar_libro,
        "4": listar_libros,
        "5": buscar_libros,
    }

    while True:
        print(MENU)
        opcion = input("Elige una opción: ").strip()

        if opcion == "6":
            print("¡Hasta pronto!")
            break
        accion = acciones.get(opcion)
        if accion is None:
            print("Opción inválida. Elige un número del 1 al 6.")
            continue
        try:
            accion(coleccion)
        except KeyboardInterrupt:
            print("\nOperación cancelada.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma terminado.")
