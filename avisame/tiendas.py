"""Búsqueda en tiendas argentinas que usan VTEX."""

from dataclasses import dataclass
from urllib.parse import quote

from .red import ErrorDeRed

TIENDAS = {
    "fravega": ("Frávega", "www.fravega.com"),
    "carrefour": ("Carrefour", "www.carrefour.com.ar"),
    "jumbo": ("Jumbo", "www.jumbo.com.ar"),
    "oncity": ("OnCity", "www.oncity.com"),
    "naldo": ("Naldo", "www.naldo.com.ar"),
    "easy": ("Easy", "www.easy.com.ar"),
    "farmacity": ("Farmacity", "www.farmacity.com"),
}
POR_PAGINA = 50
PAGINAS = 4


@dataclass
class Oferta:
    clave: str
    tienda: str
    nombre: str
    precio: float
    tachado: float
    enlace: str


def _oferta(producto, tienda):
    """La opción con stock más barata entre variantes y vendedores."""
    disponibles = [v["commertialOffer"] for i in producto["items"] for v in i["sellers"]
                   if v["commertialOffer"].get("Price", 0) > 0
                   and v["commertialOffer"].get("AvailableQuantity", 0) > 0]
    if not disponibles:
        return None
    mejor = min(disponibles, key=lambda o: o["Price"])
    return Oferta(f"{tienda}:{producto['productId']}", tienda, " ".join(producto["productName"].split()),
                  mejor["Price"], mejor.get("ListPrice") or 0, producto["link"])


def buscar(tienda, texto, desde, hasta, pedir):
    """Ofertas de menor a mayor precio, y si quedaron resultados sin mirar."""
    _, sitio = TIENDAS[tienda]
    ofertas = {}
    for pagina in range(PAGINAS):
        inicio = pagina * POR_PAGINA
        crudos = pedir(
            f"https://{sitio}/api/catalog_system/pub/products/search?ft={quote(texto)}"
            f"&fq=P:%5B{desde:.0f}%20TO%20{hasta:.0f}%5D&O=OrderByPriceASC"
            f"&_from={inicio}&_to={inicio + POR_PAGINA - 1}")
        try:
            for producto in crudos:
                oferta = _oferta(producto, tienda)
                if oferta and desde <= oferta.precio <= hasta:
                    ofertas[oferta.clave] = oferta
        except (KeyError, TypeError, AttributeError):
            raise ErrorDeRed("cambió la forma de sus datos") from None
        if len(crudos) < POR_PAGINA:
            return list(ofertas.values()), False
    return list(ofertas.values()), True
