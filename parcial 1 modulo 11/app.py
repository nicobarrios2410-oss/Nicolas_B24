"""
Gestor de artículos para un presupuesto (aplicación de línea de comandos).

Permite registrar, buscar, editar, eliminar y listar artículos.
Los datos se guardan en el archivo articulos.json, que se crea automáticamente
junto a este programa.

Uso:   python app.py

Cada artículo es un diccionario con estas claves:
    id (int), nombre (str), categoria (str), cantidad (int),
    precio (float), descripcion (str)
"""
import json
import math
import unicodedata
from pathlib import Path

# El archivo de datos queda en la misma carpeta que app.py, sin importar
# desde dónde se ejecute el programa.
ARCHIVO = Path(__file__).with_name("articulos.json")


# ======================================================================
# 1. ALMACENAMIENTO (leer y escribir el archivo JSON)
# ======================================================================
def cargar_articulos():
    """Lee los artículos del archivo. Devuelve una lista (vacía si no hay datos)."""
    if not ARCHIVO.exists():
        return []
    try:
        with open(ARCHIVO, "r", encoding="utf-8") as f:
            datos = json.load(f)
        if not isinstance(datos, list):
            raise ValueError("El archivo no contiene una lista de artículos.")
        return datos
    except (json.JSONDecodeError, ValueError):
        # Archivo dañado: se guarda una copia y se empieza de cero.
        respaldo = ARCHIVO.with_suffix(".json.bak")
        try:
            ARCHIVO.replace(respaldo)
            print(f"[!] El archivo de datos estaba dañado. Se guardó una copia en {respaldo.name}.")
        except OSError:
            print("[!] El archivo de datos estaba dañado y no se pudo respaldar.")
        return []
    except OSError as error:
        print(f"[!] No se pudo leer el archivo de datos: {error}")
        return []


def guardar_articulos(articulos):
    """Escribe la lista en el archivo. Devuelve True si se guardó bien."""
    temporal = ARCHIVO.with_suffix(".tmp")
    try:
        # Se escribe primero en un archivo temporal y luego se reemplaza,
        # para no dejar el archivo a medias si algo falla.
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(articulos, f, ensure_ascii=False, indent=2)
        temporal.replace(ARCHIVO)
        return True
    except OSError as error:
        print(f"[!] No se pudo guardar el archivo: {error}")
        return False


def siguiente_id(articulos):
    """Devuelve el próximo identificador disponible (el mayor existente + 1)."""
    return max((a["id"] for a in articulos), default=0) + 1


# ======================================================================
# 2. UTILIDADES DE TEXTO
# ======================================================================
def normalizar(texto):
    """Pasa a minúsculas y quita tildes para comparar ('Lápiz' == 'lapiz')."""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    return sin_tildes.lower().strip()


def recortar(texto, ancho):
    """Acorta un texto largo para que quepa en una columna de la tabla."""
    return texto if len(texto) <= ancho else texto[: ancho - 3] + "..."


# ======================================================================
# 3. ENTRADA DE DATOS CON VALIDACIÓN
#    Si se pasa `actual`, al presionar Enter se conserva ese valor (se usa al editar).
# ======================================================================
def pedir_texto(mensaje, obligatorio=True, actual=None):
    """Pide un texto. Si es obligatorio, no acepta vacío."""
    sufijo = f" [{actual}]" if actual not in (None, "") else ""
    ayuda = " (escribe - para dejarlo vacío)" if (actual and not obligatorio) else ""
    while True:
        valor = input(f"{mensaje}{sufijo}{ayuda}: ").strip()
        if not valor and actual is not None:
            return actual                      # Enter = conservar el valor actual
        if valor == "-" and not obligatorio:
            return ""                          # "-" = dejar el campo vacío
        if not valor and obligatorio:
            print("  [!] Este campo no puede estar vacío.")
            continue
        return valor


def pedir_entero(mensaje, minimo=0, actual=None):
    """Pide un número entero mayor o igual a `minimo`."""
    sufijo = f" [{actual}]" if actual is not None else ""
    while True:
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if not valor and actual is not None:
            return actual
        try:
            numero = int(valor)
        except ValueError:
            print("  [!] Escribe un número entero, por ejemplo 5.")
            continue
        if numero < minimo:
            print(f"  [!] El número debe ser mayor o igual a {minimo}.")
            continue
        return numero


def pedir_decimal(mensaje, minimo=0.0, actual=None):
    """Pide un número decimal (acepta coma o punto). Rechaza negativos y valores raros."""
    sufijo = f" [{actual:.2f}]" if actual is not None else ""
    while True:
        valor = input(f"{mensaje}{sufijo}: ").strip().replace(",", ".")
        if not valor and actual is not None:
            return actual
        try:
            numero = float(valor)
        except ValueError:
            print("  [!] Escribe un número válido, por ejemplo 12.50.")
            continue
        if not math.isfinite(numero):          # descarta 'nan' e 'inf'
            print("  [!] Escribe un número válido, por ejemplo 12.50.")
            continue
        if numero < minimo:
            print(f"  [!] El valor debe ser mayor o igual a {minimo}.")
            continue
        return round(numero, 2)


def pedir_confirmacion(mensaje):
    """Pregunta s/n. Devuelve True solo si la respuesta es sí."""
    while True:
        respuesta = normalizar(input(f"{mensaje} (s/n): "))
        if respuesta in ("s", "si"):
            return True
        if respuesta in ("n", "no"):
            return False
        print("  [!] Responde con 's' o 'n'.")


# ======================================================================
# 4. PRESENTACIÓN (tabla alineada)
# ======================================================================
def mostrar_tabla(articulos):
    """Imprime los artículos en columnas alineadas, con subtotales y total."""
    if not articulos:
        print("\n  (No hay artículos para mostrar)")
        return
    linea = "-" * 98
    print()
    print(f"{'ID':>4}  {'Nombre':<22} {'Categoría':<14} {'Cant.':>6} "
          f"{'Precio':>10} {'Subtotal':>12}  Descripción")
    print(linea)
    total = 0.0
    for a in articulos:
        subtotal = a["cantidad"] * a["precio"]
        total += subtotal
        print(f"{a['id']:>4}  {recortar(a['nombre'], 22):<22} "
              f"{recortar(a['categoria'], 14):<14} {a['cantidad']:>6} "
              f"{a['precio']:>10,.2f} {subtotal:>12,.2f}  {recortar(a['descripcion'], 28)}")
    print(linea)
    print(f"{'Artículos: ' + str(len(articulos)):<40}{'TOTAL:':>45} {total:>12,.2f}")


def mostrar_menu():
    print("\n" + "=" * 40)
    print("   GESTOR DE ARTÍCULOS DE PRESUPUESTO")
    print("=" * 40)
    print("  1. Registrar un artículo")
    print("  2. Buscar artículos")
    print("  3. Editar un artículo")
    print("  4. Eliminar un artículo")
    print("  5. Listar todos los artículos")
    print("  6. Salir")


# ======================================================================
# 5. OPERACIONES (una función por opción del menú)
# ======================================================================
def buscar_por(articulos, campo, texto):
    """Devuelve los artículos cuyo `campo` contiene `texto` (sin distinguir tildes ni mayúsculas)."""
    buscado = normalizar(texto)
    return [a for a in articulos if buscado in normalizar(a[campo])]


def encontrar_por_id(articulos, id_buscado):
    """Devuelve el artículo con ese id, o None si no existe."""
    for a in articulos:
        if a["id"] == id_buscado:
            return a
    return None


def registrar(articulos):
    print("\n--- Registrar artículo ---")
    nombre = pedir_texto("Nombre")
    categoria = pedir_texto("Categoría")

    # Evita registrar dos veces el mismo artículo en la misma categoría.
    for a in articulos:
        if normalizar(a["nombre"]) == normalizar(nombre) and \
           normalizar(a["categoria"]) == normalizar(categoria):
            print(f"  [!] Ya existe '{a['nombre']}' en la categoría '{a['categoria']}' "
                  f"(ID {a['id']}). Usa la opción 3 para editarlo.")
            return

    cantidad = pedir_entero("Cantidad", minimo=1)
    precio = pedir_decimal("Precio unitario")
    descripcion = pedir_texto("Descripción (opcional)", obligatorio=False)

    articulo = {
        "id": siguiente_id(articulos),
        "nombre": nombre,
        "categoria": categoria,
        "cantidad": cantidad,
        "precio": precio,
        "descripcion": descripcion,
    }
    articulos.append(articulo)
    if guardar_articulos(articulos):
        print(f"  [OK] Artículo registrado con ID {articulo['id']}.")
    else:
        print("  [!] El artículo quedó solo en memoria: se perderá al cerrar el programa.")


def buscar(articulos):
    print("\n--- Buscar artículos ---")
    print("  1. Por nombre")
    print("  2. Por categoría")
    opcion = input("Elige una opción: ").strip()
    if opcion == "1":
        campo = "nombre"
    elif opcion == "2":
        campo = "categoria"
    else:
        print("  [!] Opción no válida.")
        return
    texto = pedir_texto("Texto a buscar")
    resultados = buscar_por(articulos, campo, texto)
    if resultados:
        print(f"\n  Se encontraron {len(resultados)} artículo(s).")
    mostrar_tabla(resultados)


def editar(articulos):
    print("\n--- Editar artículo ---")
    if not articulos:
        print("  (No hay artículos registrados)")
        return
    id_buscado = pedir_entero("ID del artículo a editar", minimo=1)
    articulo = encontrar_por_id(articulos, id_buscado)
    if articulo is None:
        print(f"  [!] No existe un artículo con ID {id_buscado}.")
        return

    mostrar_tabla([articulo])
    print("\nPresiona Enter para conservar el valor que aparece entre corchetes.")
    articulo["nombre"] = pedir_texto("Nombre", actual=articulo["nombre"])
    articulo["categoria"] = pedir_texto("Categoría", actual=articulo["categoria"])
    articulo["cantidad"] = pedir_entero("Cantidad", minimo=1, actual=articulo["cantidad"])
    articulo["precio"] = pedir_decimal("Precio unitario", actual=articulo["precio"])
    articulo["descripcion"] = pedir_texto("Descripción", obligatorio=False,
                                          actual=articulo["descripcion"])
    if guardar_articulos(articulos):
        print("  [OK] Artículo actualizado.")
    else:
        print("  [!] Los cambios quedaron solo en memoria: se perderán al cerrar el programa.")


def eliminar(articulos):
    print("\n--- Eliminar artículo ---")
    if not articulos:
        print("  (No hay artículos registrados)")
        return
    entrada = pedir_texto("ID o nombre del artículo a eliminar")

    if entrada.isdigit():                      # se escribió un ID
        articulo = encontrar_por_id(articulos, int(entrada))
        if articulo is None:
            print(f"  [!] No existe un artículo con ID {entrada}.")
            return
    else:                                      # se escribió un nombre
        exactas = [a for a in articulos if normalizar(a["nombre"]) == normalizar(entrada)]
        coincidencias = exactas or buscar_por(articulos, "nombre", entrada)
        if not coincidencias:
            print(f"  [!] No se encontró ningún artículo llamado '{entrada}'.")
            return
        if len(coincidencias) > 1:
            print("\n  Hay varios artículos que coinciden. Vuelve a intentarlo con el ID:")
            mostrar_tabla(coincidencias)
            return
        articulo = coincidencias[0]

    mostrar_tabla([articulo])
    if not pedir_confirmacion("\n¿Seguro que quieres eliminarlo?"):
        print("  Operación cancelada.")
        return
    articulos.remove(articulo)
    if guardar_articulos(articulos):
        print("  [OK] Artículo eliminado.")
    else:
        print("  [!] El cambio quedó solo en memoria: se perderá al cerrar el programa.")


def listar(articulos):
    print("\n--- Todos los artículos ---")
    mostrar_tabla(articulos)


# ======================================================================
# 6. PROGRAMA PRINCIPAL
# ======================================================================
def main():
    articulos = cargar_articulos()
    acciones = {"1": registrar, "2": buscar, "3": editar, "4": eliminar, "5": listar}

    while True:
        mostrar_menu()
        opcion = input("\nElige una opción: ").strip()
        if opcion == "6":
            print("\n¡Hasta luego!")
            break
        accion = acciones.get(opcion)
        if accion is None:
            print("  [!] Opción no válida. Elige un número del 1 al 6.")
            continue
        accion(articulos)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C o fin de la entrada: salir sin mostrar errores técnicos
        print("\n\nPrograma interrumpido. ¡Hasta luego!")
