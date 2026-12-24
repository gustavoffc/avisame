"""Comparar nombres y escribir precios y fechas como en Argentina."""

import re
import unicodedata

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def normalizar(texto):
    sin_tildes = unicodedata.normalize("NFD", texto.lower())
    limpio = "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")
    limpio = re.sub(r"[^a-z0-9]+", " ", limpio).strip()
    # "16 GB" y "16GB" tienen que ser lo mismo
    return re.sub(r"\b(\d+) (gb|tb|mb|hz|kg|cm|mm|ml|w)\b", r"\1\2", limpio)


def raiz(palabra):
    """Quita plural y género: auriculares → auricular, negras → negr."""
    if len(palabra) <= 3 or palabra[0].isdigit():
        return palabra
    return re.sub(r"(?:[aeo]?s|[aeo])$", "", palabra)


def raices(texto):
    return {raiz(p) for p in normalizar(texto).split()}


def contiene(nombre, buscado):
    return raices(buscado) <= raices(nombre)


def es_accesorio(nombre, buscado):
    """«Molde para freidora» no es una freidora: lo buscado aparece recién después de «para»."""
    palabras, pedidas = normalizar(nombre).split(), normalizar(buscado).split()
    corte = next((n for n, p in enumerate(palabras) if p in ("para", "p")), None)
    if corte is None or "para" in pedidas:
        return False
    return raiz(pedidas[0]) not in {raiz(p) for p in palabras[:corte]}


def pesos(monto):
    return "$" + f"{round(monto):,}".replace(",", ".")


def dolares(monto):
    return "USD " + f"{monto:.2f}".replace(".", ",")


def fecha_larga(dia):
    return f"{DIAS[dia.weekday()]} {dia.day} de {MESES[dia.month - 1]}"


def dentro_de(dias):
    if dias == 0:
        return "Es hoy"
    if dias == 1:
        return "Es mañana"
    return f"Faltan {dias} días"
