"""Avisa cuando un juego de Steam llega al precio buscado."""

from urllib.parse import quote

from .avisos import Aviso, Resultado
from .red import ErrorDeRed
from .texto import contiene, dolares, normalizar

SECCION = "🎮 Juegos"
FUENTE = "Steam"


def _encontrar(juego, pedir):
    """(número, nombre) del juego en Steam, o None si no aparece."""
    if juego.id:
        datos = pedir(f"https://store.steampowered.com/api/appdetails?appids={juego.id}&cc=ar&filters=basic")
        ficha = datos[str(juego.id)]
        return (juego.id, ficha["data"]["name"]) if ficha["success"] else None
    datos = pedir(f"https://store.steampowered.com/api/storesearch/?term={quote(juego.nombre)}&l=spanish&cc=ar")
    juegos = [j for j in datos["items"] if j["type"] == "app"]
    iguales = [j for j in juegos if normalizar(j["name"]) == normalizar(juego.nombre)]
    parecidos = [j for j in juegos if contiene(j["name"], juego.nombre)]
    for elegido in (iguales or parecidos)[:1]:
        return elegido["id"], elegido["name"]
    return None


def _precios(numeros, pedir):
    """número → (precio, precio sin oferta) en dólares, o None si no se vende."""
    lista = ",".join(map(str, numeros))
    datos = pedir(f"https://store.steampowered.com/api/appdetails?appids={lista}&cc=ar&filters=price_overview")
    precios = {}
    for numero in numeros:
        ficha = datos[str(numero)]
        detalle = ficha.get("data") if ficha["success"] else None
        precio = detalle.get("price_overview") if isinstance(detalle, dict) else None
        if precio and precio["currency"] != "USD":
            raise ErrorDeRed("devolvió los precios en otra moneda")
        precios[numero] = (precio["final"] / 100, precio["initial"] / 100) if precio else None
    return precios


def _detalle(precio, normal):
    if precio < normal:
        return f"Está {round((1 - precio / normal) * 100)} % más barato: antes {dolares(normal)}."
    return ""


def revisar(juegos, memoria, pedir):
    resultado = Resultado()
    recuerdos, vigentes, nuevos = dict(memoria["juegos"]), {}, set()
    try:
        for juego in juegos:
            clave = str(juego.id or normalizar(juego.nombre))
            if clave not in recuerdos or recuerdos[clave]["id"] is None:
                encontrado = _encontrar(juego, pedir)
                if encontrado is None:
                    if clave not in recuerdos:
                        resultado.avisos.append(Aviso(
                            SECCION, f"No encontré «{juego.nombre or juego.id}» en Steam",
                            "Revisá el nombre, o poné el «id» que aparece en la dirección del juego."))
                    vigentes[clave] = {"id": None, "nombre": juego.nombre, "avisado": None}
                    continue
                recuerdos[clave] = {"id": encontrado[0], "nombre": encontrado[1], "avisado": None}
                nuevos.add(clave)
            vigentes[clave] = recuerdos[clave]

        numeros = sorted({r["id"] for r in vigentes.values() if r["id"]})
        precios = _precios(numeros, pedir) if numeros else {}
    except ErrorDeRed as error:
        return Resultado(fallas={FUENTE: str(error)})
    except (KeyError, TypeError, AttributeError):
        return Resultado(fallas={FUENTE: "cambió la forma de sus datos"})

    for juego in juegos:
        clave = str(juego.id or normalizar(juego.nombre))
        recuerdo = vigentes[clave]
        if recuerdo["id"] is None:
            continue
        enlace = f"https://store.steampowered.com/app/{recuerdo['id']}/"
        actual = precios[recuerdo["id"]]
        if actual is None:
            if clave in nuevos:
                resultado.avisos.append(Aviso(SECCION, f"Empecé a mirar {recuerdo['nombre']}",
                                              "Hoy no tiene precio en Steam: puede ser gratis o no estar a la venta.",
                                              enlace))
            continue
        precio, normal = actual
        conviene = precio <= juego.hasta if juego.hasta is not None else precio < normal
        if conviene and (recuerdo["avisado"] is None or precio < recuerdo["avisado"]):
            resultado.avisos.append(Aviso(SECCION, f"{recuerdo['nombre']} está a {dolares(precio)}",
                                          _detalle(precio, normal), enlace))
            recuerdo["avisado"] = precio
        elif not conviene:
            recuerdo["avisado"] = None
            if clave in nuevos:
                espera = f"baje a {dolares(juego.hasta)}" if juego.hasta is not None else "tenga descuento"
                resultado.avisos.append(Aviso(SECCION, f"Empecé a mirar {recuerdo['nombre']}: {dolares(precio)}",
                                              f"Te escribo cuando {espera}.", enlace))
    memoria["juegos"] = vigentes
    if juegos:
        resultado.bien.add(FUENTE)
    return resultado
