"""
Biblioteca personal - CLI con KeyDB (compatible con Redis) usando redis-py.

Modelo de datos:
  libro:<id>          -> STRING con el libro serializado en JSON
  libros:contador     -> STRING numérico (INCR) para generar IDs únicos
"""

import json
import os
import sys
from typing import Optional

import redis
from dotenv import load_dotenv

# ----------------------------------------------------------------------
# Configuración
# ----------------------------------------------------------------------
load_dotenv()

KEYDB_HOST = os.getenv("KEYDB_HOST", "localhost")
KEYDB_PORT = int(os.getenv("KEYDB_PORT", "6379"))
KEYDB_DB = int(os.getenv("KEYDB_DB", "0"))
KEYDB_PASSWORD = os.getenv("KEYDB_PASSWORD") or None

PREFIJO = "libro:"
CLAVE_CONTADOR = "libros:contador"
ESTADOS = {"1": "Pendiente", "2": "Leyendo", "3": "Leído"}


# ----------------------------------------------------------------------
# Capa de acceso a datos
# ----------------------------------------------------------------------
class RepositorioLibros:
    """Operaciones CRUD sobre KeyDB."""

    def __init__(self) -> None:
        self.db = redis.Redis(
            host=KEYDB_HOST,
            port=KEYDB_PORT,
            db=KEYDB_DB,
            password=KEYDB_PASSWORD,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )
        self.db.ping()  # Falla temprano si no hay conexión

    @staticmethod
    def _clave(libro_id: int) -> str:
        return f"{PREFIJO}{libro_id}"

    def crear(self, titulo: str, autor: str, genero: str, estado: str) -> dict:
        libro_id = self.db.incr(CLAVE_CONTADOR)  # ID único y atómico
        libro = {
            "id": libro_id,
            "titulo": titulo,
            "autor": autor,
            "genero": genero,
            "estado": estado,
        }
        self.db.set(self._clave(libro_id), json.dumps(libro, ensure_ascii=False))
        return libro

    def obtener(self, libro_id: int) -> Optional[dict]:
        datos = self.db.get(self._clave(libro_id))
        return json.loads(datos) if datos else None

    def actualizar(self, libro: dict) -> bool:
        # xx=True: solo escribe si la clave ya existe
        resultado = self.db.set(
            self._clave(libro["id"]),
            json.dumps(libro, ensure_ascii=False),
            xx=True,
        )
        return bool(resultado)

    def eliminar(self, libro_id: int) -> bool:
        return self.db.delete(self._clave(libro_id)) > 0

    def listar(self) -> list[dict]:
        # SCAN (no bloquea el servidor, a diferencia de KEYS)
        claves = list(self.db.scan_iter(match=f"{PREFIJO}*", count=100))
        if not claves:
            return []
        libros = []
        for valor in self.db.mget(claves):
            if valor:
                try:
                    libros.append(json.loads(valor))
                except json.JSONDecodeError:
                    continue  # Ignora valores corruptos
        return sorted(libros, key=lambda l: l["id"])

    def buscar(self, campo: str, texto: str) -> list[dict]:
        texto = texto.lower()
        return [l for l in self.listar() if texto in str(l.get(campo, "")).lower()]


# ----------------------------------------------------------------------
# Utilidades de interfaz
# ----------------------------------------------------------------------
def pedir_texto(mensaje: str, actual: Optional[str] = None) -> str:
    """Pide un texto no vacío. Si hay valor actual, Enter lo conserva."""
    while True:
        sufijo = f" [{actual}]" if actual is not None else ""
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if valor:
            return valor
        if actual is not None:
            return actual
        print("  ⚠ El campo no puede estar vacío.")


def pedir_estado(actual: Optional[str] = None) -> str:
    print("Estado de lectura:")
    for k, v in ESTADOS.items():
        print(f"  {k}. {v}")
    while True:
        sufijo = f" [{actual}]" if actual else ""
        opcion = input(f"Elige una opción{sufijo}: ").strip()
        if opcion in ESTADOS:
            return ESTADOS[opcion]
        if not opcion and actual:
            return actual
        print("  ⚠ Opción no válida.")


def pedir_id(mensaje: str = "ID del libro") -> Optional[int]:
    valor = input(f"{mensaje}: ").strip()
    if not valor.isdigit():
        print("  ⚠ El ID debe ser un número entero.")
        return None
    return int(valor)


def mostrar_libros(libros: list[dict]) -> None:
    if not libros:
        print("\n  (No hay libros para mostrar)")
        return
    print(f"\n{'ID':<5}{'Título':<30}{'Autor':<22}{'Género':<16}{'Estado':<10}")
    print("-" * 83)
    for l in libros:
        print(
            f"{l['id']:<5}{l['titulo'][:28]:<30}{l['autor'][:20]:<22}"
            f"{l['genero'][:14]:<16}{l['estado']:<10}"
        )
    print(f"\nTotal: {len(libros)} libro(s)")


# ----------------------------------------------------------------------
# Acciones del menú
# ----------------------------------------------------------------------
def agregar(repo: RepositorioLibros) -> None:
    print("\n--- Agregar libro ---")
    titulo = pedir_texto("Título")
    autor = pedir_texto("Autor")
    genero = pedir_texto("Género")
    estado = pedir_estado()
    libro = repo.crear(titulo, autor, genero, estado)
    print(f"✔ Libro agregado con ID {libro['id']}.")


def actualizar(repo: RepositorioLibros) -> None:
    print("\n--- Actualizar libro ---")
    libro_id = pedir_id()
    if libro_id is None:
        return
    libro = repo.obtener(libro_id)
    if not libro:
        print("  ✘ No existe un libro con ese ID.")
        return
    print("(Presiona Enter para conservar el valor actual)")
    libro["titulo"] = pedir_texto("Título", libro["titulo"])
    libro["autor"] = pedir_texto("Autor", libro["autor"])
    libro["genero"] = pedir_texto("Género", libro["genero"])
    libro["estado"] = pedir_estado(libro["estado"])
    if repo.actualizar(libro):
        print("✔ Libro actualizado.")
    else:
        print("  ✘ El libro fue eliminado mientras lo editabas.")


def eliminar(repo: RepositorioLibros) -> None:
    print("\n--- Eliminar libro ---")
    libro_id = pedir_id()
    if libro_id is None:
        return
    libro = repo.obtener(libro_id)
    if not libro:
        print("  ✘ No existe un libro con ese ID.")
        return
    confirmar = input(f"¿Eliminar '{libro['titulo']}'? (s/N): ").strip().lower()
    if confirmar == "s":
        repo.eliminar(libro_id)
        print("✔ Libro eliminado.")
    else:
        print("Operación cancelada.")


def listar(repo: RepositorioLibros) -> None:
    print("\n--- Listado de libros ---")
    mostrar_libros(repo.listar())


def buscar(repo: RepositorioLibros) -> None:
    print("\n--- Buscar libros ---")
    print("Buscar por:\n  1. Título\n  2. Autor\n  3. Género")
    campos = {"1": "titulo", "2": "autor", "3": "genero"}
    opcion = input("Opción: ").strip()
    if opcion not in campos:
        print("  ⚠ Opción no válida.")
        return
    texto = pedir_texto("Texto a buscar")
    mostrar_libros(repo.buscar(campos[opcion], texto))


MENU = """
===== BIBLIOTECA PERSONAL (KeyDB) =====
1. Agregar libro
2. Actualizar libro
3. Eliminar libro
4. Ver listado de libros
5. Buscar libros
6. Salir
"""


def main() -> None:
    try:
        repo = RepositorioLibros()
    except redis.exceptions.AuthenticationError:
        sys.exit("✘ Error de autenticación: revisa KEYDB_PASSWORD en el archivo .env")
    except (redis.exceptions.ConnectionError, redis.exceptions.TimeoutError):
        sys.exit(
            f"✘ No se pudo conectar a KeyDB en {KEYDB_HOST}:{KEYDB_PORT}. "
            "¿Está el servidor encendido?"
        )

    print(f"✔ Conectado a KeyDB en {KEYDB_HOST}:{KEYDB_PORT}")

    acciones = {
        "1": agregar,
        "2": actualizar,
        "3": eliminar,
        "4": listar,
        "5": buscar,
    }

    while True:
        print(MENU)
        opcion = input("Selecciona una opción: ").strip()
        if opcion == "6":
            print("¡Hasta pronto! 👋")
            break
        accion = acciones.get(opcion)
        if not accion:
            print("  ⚠ Opción no válida.")
            continue
        try:
            accion(repo)
        except (redis.exceptions.ConnectionError, redis.exceptions.TimeoutError):
            print("  ✘ Se perdió la conexión con KeyDB. Intenta de nuevo.")
        except redis.exceptions.RedisError as e:
            print(f"  ✘ Error de KeyDB: {e}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado.")
