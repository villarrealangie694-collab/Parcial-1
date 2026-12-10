#!/usr/bin/env python3
"""
Gestor de artículos para un sistema de registro de presupuesto.

Funciones: registrar, buscar, editar, eliminar y listar artículos.
Los datos se guardan en un archivo JSON (articulos.json) junto al script.

Uso:  python app.py
"""

import json
import os
import unicodedata

# Archivo de almacenamiento (en la misma carpeta que este script)
ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "articulos.json")


# ---------------------------------------------------------------------------
# Persistencia
# ---------------------------------------------------------------------------
def cargar_articulos():
    """Lee los artículos del archivo JSON. Devuelve una lista (vacía si no existe)."""
    if not os.path.exists(ARCHIVO):
        return []
    try:
        with open(ARCHIVO, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, list) else []
    except (json.JSONDecodeError, OSError) as e:
        print(f"Aviso: No se pudo leer '{ARCHIVO}': {e}. Se iniciará con una lista vacía.")
        return []


def guardar_articulos(articulos):
    """Guarda la lista en disco. Escribe en un temporal y reemplaza para evitar corrupción."""
    tmp = ARCHIVO + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(articulos, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ARCHIVO)
        return True
    except OSError as e:
        print(f"Error al guardar los datos: {e}")
        return False


# ---------------------------------------------------------------------------
# Utilidades de entrada y validación
# ---------------------------------------------------------------------------
def pedir_texto(mensaje, actual=None, obligatorio=True):
    """
    Pide un texto al usuario.
    - Si 'actual' se indica (modo edición), Enter conserva el valor actual.
    - Si es obligatorio, no acepta campos vacíos.
    """
    sufijo = f" [{actual}]" if actual is not None else ""
    while True:
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if valor:
            return valor
        if actual is not None:
            return actual
        if not obligatorio:
            return ""
        print("   Aviso: Este campo no puede estar vacío.")


def pedir_entero(mensaje, actual=None):
    """Pide un entero >= 0 (Enter conserva el valor actual en edición)."""
    sufijo = f" [{actual}]" if actual is not None else ""
    while True:
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if not valor and actual is not None:
            return actual
        try:
            n = int(valor)
            if n < 0:
                raise ValueError
            return n
        except ValueError:
            print("   Aviso: Ingresa un número entero mayor o igual a 0.")


def pedir_decimal(mensaje, actual=None):
    """Pide un número decimal >= 0 (acepta coma o punto como separador)."""
    sufijo = f" [{actual:.2f}]" if actual is not None else ""
    while True:
        valor = input(f"{mensaje}{sufijo}: ").strip().replace(",", ".")
        if not valor and actual is not None:
            return actual
        try:
            n = float(valor)
            if n < 0:
                raise ValueError
            return round(n, 2)
        except ValueError:
            print("   Aviso: Ingresa un número válido mayor o igual a 0 (ej. 12.50).")


def confirmar(mensaje):
    """Pregunta sí/no. Devuelve True si el usuario responde 's' o 'si'."""
    return input(f"{mensaje} (s/n): ").strip().lower() in ("s", "si", "sí")


def normalizar(texto):
    """Minúsculas y sin acentos, para búsquedas flexibles."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def siguiente_id(articulos):
    """Genera un ID nuevo (máximo existente + 1)."""
    return max((a["id"] for a in articulos), default=0) + 1


# ---------------------------------------------------------------------------
# Presentación
# ---------------------------------------------------------------------------
def mostrar_tabla(articulos):
    """Imprime los artículos en una tabla alineada con el subtotal de cada uno."""
    if not articulos:
        print("   (sin resultados)")
        return

    # Anchos de columna según el contenido (con topes para que no se desborde)
    w_nom = min(max(len("Nombre"), *(len(a["nombre"]) for a in articulos)), 25)
    w_cat = min(max(len("Categoría"), *(len(a["categoria"]) for a in articulos)), 18)
    w_des = min(max(len("Descripción"), *(len(a["descripcion"]) for a in articulos)), 30)

    def corta(texto, ancho):
        return texto if len(texto) <= ancho else texto[: ancho - 1] + "…"

    encabezado = (
        f"{'ID':>4}  {'Nombre':<{w_nom}}  {'Categoría':<{w_cat}}  "
        f"{'Cant.':>6}  {'P. Unit.':>10}  {'Subtotal':>11}  {'Descripción':<{w_des}}"
    )
    print(encabezado)
    print("-" * len(encabezado))

    total = 0.0
    for a in articulos:
        subtotal = a["cantidad"] * a["precio_unitario"]
        total += subtotal
        print(
            f"{a['id']:>4}  {corta(a['nombre'], w_nom):<{w_nom}}  "
            f"{corta(a['categoria'], w_cat):<{w_cat}}  {a['cantidad']:>6}  "
            f"{a['precio_unitario']:>10.2f}  {subtotal:>11.2f}  "
            f"{corta(a['descripcion'], w_des):<{w_des}}"
        )
    print("-" * len(encabezado))
    print(f"{'TOTAL':>{len(encabezado) - 11 - 2 - w_des}}  {total:>11.2f}")


# ---------------------------------------------------------------------------
# Operaciones principales
# ---------------------------------------------------------------------------
def registrar(articulos):
    """Registra un nuevo artículo."""
    print("\nNUEVO ARTÍCULO")
    articulo = {
        "id": siguiente_id(articulos),
        "nombre": pedir_texto("Nombre"),
        "categoria": pedir_texto("Categoría"),
        "cantidad": pedir_entero("Cantidad"),
        "precio_unitario": pedir_decimal("Precio unitario"),
        "descripcion": pedir_texto("Descripción (opcional)", obligatorio=False),
    }
    articulos.append(articulo)
    if guardar_articulos(articulos):
        print(f"Artículo '{articulo['nombre']}' registrado con ID {articulo['id']}.")


def buscar_coincidencias(articulos, termino):
    """Devuelve los artículos cuyo nombre o categoría contienen el término."""
    t = normalizar(termino)
    return [
        a for a in articulos
        if t in normalizar(a["nombre"]) or t in normalizar(a["categoria"])
    ]


def buscar(articulos):
    """Busca por nombre o categoría (coincidencia parcial, sin distinguir acentos)."""
    print("\nBUSCAR ARTÍCULOS")
    termino = pedir_texto("Nombre o categoría a buscar")
    resultados = buscar_coincidencias(articulos, termino)
    print(f"\n{len(resultados)} resultado(s):\n")
    mostrar_tabla(resultados)


def seleccionar_articulo(articulos, accion):
    """
    Pide un ID o un nombre y devuelve el artículo elegido (o None).
    Si el nombre coincide con varios artículos, pide elegir por ID.
    """
    entrada = pedir_texto(f"ID o nombre del artículo a {accion}")

    if entrada.isdigit():  # Búsqueda por ID
        for a in articulos:
            if a["id"] == int(entrada):
                return a
        print("   Aviso: No existe un artículo con ese ID.")
        return None

    # Búsqueda por nombre (parcial)
    t = normalizar(entrada)
    coincidencias = [a for a in articulos if t in normalizar(a["nombre"])]
    if not coincidencias:
        print("   Aviso: No se encontró ningún artículo con ese nombre.")
        return None
    if len(coincidencias) == 1:
        return coincidencias[0]

    print("\nVarios artículos coinciden:\n")
    mostrar_tabla(coincidencias)
    ids = {a["id"] for a in coincidencias}
    print()
    while True:
        elegido = input("Escribe el ID a usar (Enter para cancelar): ").strip()
        if not elegido:
            return None
        if elegido.isdigit() and int(elegido) in ids:
            return next(a for a in coincidencias if a["id"] == int(elegido))
        print("   Aviso: ID no válido; elige uno de la lista.")


def editar(articulos):
    """Edita los campos de un artículo (Enter mantiene el valor actual)."""
    print("\nEDITAR ARTÍCULO")
    if not articulos:
        print("   No hay artículos registrados.")
        return
    a = seleccionar_articulo(articulos, "editar")
    if a is None:
        return

    print("\n(Presiona Enter para conservar el valor actual)\n")
    a["nombre"] = pedir_texto("Nombre", actual=a["nombre"])
    a["categoria"] = pedir_texto("Categoría", actual=a["categoria"])
    a["cantidad"] = pedir_entero("Cantidad", actual=a["cantidad"])
    a["precio_unitario"] = pedir_decimal("Precio unitario", actual=a["precio_unitario"])
    a["descripcion"] = pedir_texto(
        "Descripción", actual=a["descripcion"] or None, obligatorio=False
    )
    if guardar_articulos(articulos):
        print(f"Artículo ID {a['id']} actualizado.")


def eliminar(articulos):
    """Elimina un artículo por ID o nombre, con confirmación."""
    print("\nELIMINAR ARTÍCULO")
    if not articulos:
        print("   No hay artículos registrados.")
        return
    a = seleccionar_articulo(articulos, "eliminar")
    if a is None:
        return

    print()
    mostrar_tabla([a])
    if confirmar(f"\n¿Eliminar '{a['nombre']}' definitivamente?"):
        articulos.remove(a)
        if guardar_articulos(articulos):
            print("Artículo eliminado.")
    else:
        print("Operación cancelada.")


def listar(articulos):
    """Muestra todos los artículos registrados."""
    print("\nLISTA DE ARTÍCULOS\n")
    if not articulos:
        print("   No hay artículos registrados todavía.")
        return
    mostrar_tabla(sorted(articulos, key=lambda a: a["id"]))


# ---------------------------------------------------------------------------
# Menú principal
# ---------------------------------------------------------------------------
MENU = """
=========================================
   GESTOR DE ARTÍCULOS DE PRESUPUESTO
=========================================
 1. Registrar artículo
 2. Buscar artículos
 3. Editar artículo
 4. Eliminar artículo
 5. Listar todos los artículos
 0. Salir
-----------------------------------------"""


def main():
    articulos = cargar_articulos()
    acciones = {
        "1": registrar,
        "2": buscar,
        "3": editar,
        "4": eliminar,
        "5": listar,
    }

    while True:
        print(MENU)
        try:
            opcion = input("Elige una opción: ").strip()
            if opcion == "0":
                print("\n¡Hasta pronto!")
                break
            accion = acciones.get(opcion)
            if accion:
                accion(articulos)
            else:
                print("Aviso: Opción no válida. Intenta de nuevo.")
        except (KeyboardInterrupt, EOFError):
            # Ctrl+C / Ctrl+D: salida limpia (los datos ya se guardan en cada cambio)
            print("\n\nPrograma interrumpido. ¡Hasta pronto!")
            break
        except Exception as e:  # Red de seguridad para errores inesperados
            print(f"Error: Ocurrió un error inesperado: {e}")


if __name__ == "__main__":
    main()
