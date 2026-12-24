from datetime import date, timedelta

import pytest

from avisame import memoria
from avisame.red import ErrorDeRed


def producto(numero, nombre, precio, tachado=None, stock=10):
    oferta = {"Price": precio, "ListPrice": tachado or precio, "AvailableQuantity": stock}
    return {"productId": str(numero), "productName": nombre, "link": f"https://tienda/{numero}/p",
            "items": [{"sellers": [{"commertialOffer": oferta}]}]}


class Internet:
    """Responde según un pedazo de la dirección. Un texto en vez de datos es una falla."""

    def __init__(self, **respuestas):
        self.respuestas = respuestas
        self.pedidos = []

    def __call__(self, url, datos=None):
        self.pedidos.append(url)
        for pedazo, respuesta in self.respuestas.items():
            if pedazo in url:
                if isinstance(respuesta, str):
                    raise ErrorDeRed(respuesta)
                return respuesta(url) if callable(respuesta) else respuesta
        raise AssertionError(f"pedido inesperado: {url}")


@pytest.fixture
def recuerdo():
    return memoria.vacia()


@pytest.fixture
def dia():
    inicio = date(2027, 1, 4)  # lunes
    return lambda n: inicio + timedelta(days=n)
