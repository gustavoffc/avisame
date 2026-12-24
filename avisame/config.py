"""Lee avisos.toml y explica en español lo que esté mal."""

import difflib
import math
import re
import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime

from .texto import normalizar
from .tiendas import TIENDAS

TIENDAS_INICIALES = ("fravega", "carrefour", "jumbo", "oncity")
REPETIR = {"": "", "todos los meses": "mes", "todos los años": "año"}


class ErrorDeLista(Exception):
    """avisos.toml tiene algo que corregir."""


@dataclass
class Producto:
    busco: str
    hasta: float
    desde: float = 0
    sin: list = field(default_factory=list)
    tiendas: list = field(default_factory=lambda: list(TIENDAS_INICIALES))


@dataclass
class Juego:
    nombre: str = ""
    hasta: float | None = None
    id: int | None = None


@dataclass
class Fecha:
    que: str
    cuando: date
    avisar: list = field(default_factory=lambda: [7, 1])
    repetir: str = ""


@dataclass
class Lista:
    productos: list = field(default_factory=list)
    juegos: list = field(default_factory=list)
    fechas: list = field(default_factory=list)
    feriados: bool = True
    baja_minima: float = 10
    silencio: tuple = (23, 8)


def _numero(escrito):
    """En Argentina 50.000 son cincuenta mil, no cincuenta."""
    if re.fullmatch(r"[+-]?\d{1,3}\.\d{3}", escrito):
        return int(escrito.replace(".", ""))
    return float(escrito)


def _claves(tabla, permitidas, donde):
    if not isinstance(tabla, dict):
        raise ErrorDeLista(f"{donde}: está mal escrito. Mirá el ejemplo del principio del archivo.")
    for clave in tabla:
        if clave not in permitidas:
            parecida = difflib.get_close_matches(clave, permitidas, 1)
            pista = f" ¿Quisiste poner «{parecida[0]}»?" if parecida else f" Se puede usar: {', '.join(permitidas)}."
            raise ErrorDeLista(f"{donde}: no conozco «{clave}».{pista}")


def _texto(tabla, clave, donde):
    valor = tabla.get(clave)
    if not isinstance(valor, str) or not normalizar(valor):
        raise ErrorDeLista(f"{donde}: falta «{clave}», entre comillas.")
    return valor.strip()


def _monto(tabla, clave, donde, omision=None):
    if clave not in tabla:
        return omision
    valor = tabla[clave]
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not 0 <= valor < math.inf:
        raise ErrorDeLista(f"{donde}: «{clave}» tiene que ser un número, sin comillas ni signo $.")
    return valor


def _lista_de(tabla, clave, tipo, donde, omision):
    valor = tabla.get(clave, omision)
    if not isinstance(valor, list) or any(isinstance(v, bool) or not isinstance(v, tipo) for v in valor):
        que = "textos entre comillas" if tipo is str else "números"
        raise ErrorDeLista(f"{donde}: «{clave}» tiene que ser una lista de {que}, entre corchetes.")
    return valor


def _producto(tabla, donde):
    _claves(tabla, ["busco", "hasta", "desde", "sin", "tiendas"], donde)
    busco = _texto(tabla, "busco", donde)
    donde = f"Producto «{busco}»"
    hasta = _monto(tabla, "hasta", donde)
    if not hasta:
        raise ErrorDeLista(f"{donde}: falta «hasta», el precio máximo.")
    desde = _monto(tabla, "desde", donde, 0)
    if desde >= hasta:
        raise ErrorDeLista(f"{donde}: «desde» tiene que ser menor que «hasta».")
    sin = [s for s in _lista_de(tabla, "sin", str, donde, []) if normalizar(s)]
    tiendas = []
    for escrita in _lista_de(tabla, "tiendas", str, donde, list(TIENDAS_INICIALES)):
        clave = normalizar(escrita).replace(" ", "")
        if clave not in TIENDAS:
            raise ErrorDeLista(f"{donde}: no conozco la tienda «{escrita}». Están: {', '.join(TIENDAS)}.")
        if clave not in tiendas:
            tiendas.append(clave)
    if not tiendas:
        raise ErrorDeLista(f"{donde}: poné al menos una tienda, o borrá la línea «tiendas» para usar las de siempre.")
    return Producto(busco, hasta, desde, sin, tiendas)


def _juego(tabla, donde):
    _claves(tabla, ["nombre", "hasta", "id"], donde)
    numero = tabla.get("id")
    if numero is not None and (isinstance(numero, bool) or not isinstance(numero, int)):
        raise ErrorDeLista(f"{donde}: «id» es el número que aparece en la dirección del juego en Steam.")
    nombre = _texto(tabla, "nombre", donde) if numero is None or "nombre" in tabla else ""
    return Juego(nombre, _monto(tabla, "hasta", donde), numero)


def _fecha(tabla, donde):
    _claves(tabla, ["que", "cuando", "avisar", "repetir"], donde)
    que = _texto(tabla, "que", donde)
    donde = f"Fecha «{que}»"
    cuando = tabla.get("cuando")
    if isinstance(cuando, str):
        try:
            cuando = datetime.strptime(cuando.strip(), "%d/%m/%Y").date()
        except ValueError:
            cuando = None
    if isinstance(cuando, datetime):
        cuando = cuando.date()
    if not isinstance(cuando, date):
        raise ErrorDeLista(f"{donde}: «cuando» se escribe así: \"15/01/2027\", entre comillas.")
    avisar = _lista_de(tabla, "avisar", int, donde, [7, 1])
    if not avisar or min(avisar) < 0:
        raise ErrorDeLista(f"{donde}: «avisar» son los días de anticipación, por ejemplo [7, 1].")
    repetir = tabla.get("repetir", "")
    if repetir not in REPETIR:
        raise ErrorDeLista(f"{donde}: «repetir» puede ser \"todos los meses\" o \"todos los años\".")
    return Fecha(que, cuando, sorted(set(avisar)), REPETIR[repetir])


def _ajustes(tabla):
    _claves(tabla, ["feriados", "baja_minima", "silencio"], "Ajustes")
    feriados = tabla.get("feriados", True)
    if not isinstance(feriados, bool):
        raise ErrorDeLista("Ajustes: «feriados» puede ser true o false, sin comillas.")
    baja = _monto(tabla, "baja_minima", "Ajustes", 10)
    if not 1 <= baja <= 90:
        raise ErrorDeLista("Ajustes: «baja_minima» es un porcentaje entre 1 y 90.")
    silencio = _lista_de(tabla, "silencio", int, "Ajustes", [23, 8])
    if silencio and (len(silencio) != 2 or not all(0 <= h <= 23 for h in silencio)):
        raise ErrorDeLista("Ajustes: «silencio» son dos horas, por ejemplo [23, 8]. Para no usarlo, poné [].")
    return {"feriados": feriados, "baja_minima": baja, "silencio": tuple(silencio)}


def leer(texto):
    try:
        datos = tomllib.loads(texto.lstrip("\ufeff"), parse_float=_numero)
    except tomllib.TOMLDecodeError as error:
        linea = re.search(r"line (\d+)", str(error))
        lugar = f"cerca de la línea {linea[1]}" if linea else "al final del archivo"
        raise ErrorDeLista(
            f"No entiendo lo que está escrito {lugar}. Fijate que los textos tengan comillas "
            "y que los precios vayan sin $ ni puntos (50000).") from None
    _claves(datos, ["productos", "juegos", "fechas", "ajustes"], "Tu lista")
    partes = {}
    for clave, armar, nombre in (("productos", _producto, "Producto"), ("juegos", _juego, "Juego"),
                                 ("fechas", _fecha, "Fecha")):
        tablas = datos.get(clave, [])
        if not isinstance(tablas, list):
            raise ErrorDeLista(f"Cada {nombre.lower()} empieza con [[{clave}]], con dos corchetes de cada lado.")
        partes[clave] = [armar(t, f"{nombre} {n}") for n, t in enumerate(tablas, 1)]
    return Lista(**partes, **_ajustes(datos.get("ajustes", {})))
