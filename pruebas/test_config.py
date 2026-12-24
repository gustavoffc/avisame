from datetime import date
from pathlib import Path

import pytest

from avisame.config import ErrorDeLista, leer


def test_la_plantilla_es_valida():
    lista = leer((Path(__file__).parent.parent / "plantilla/avisos.toml").read_text(encoding="utf-8"))
    assert lista.productos[0].hasta == 40000 and lista.juegos[0].hasta == 5.5
    assert lista.fechas[0].cuando == date(2027, 1, 15) and lista.fechas[0].avisar == [1, 7, 14]


def test_cincuenta_mil_con_punto():
    assert leer('[[productos]]\nbusco = "tv"\nhasta = 350.000').productos[0].hasta == 350000


def test_tiendas_como_las_escriba_la_gente():
    lista = leer('[[productos]]\nbusco = "tv"\nhasta = 1\ntiendas = ["Frávega", "On City"]')
    assert lista.productos[0].tiendas == ["fravega", "oncity"]


@pytest.mark.parametrize("texto, pista", [
    ('[[productos]]\nbusco = tv\nhasta = 1', "línea 2"),
    ('[[productos]]\nbusco = "tv"\nhasta = $500', "línea 3"),
    ('[[productos]]\nbusco = "tv', "comillas"),
    ('[[productos]]\nbusco = "tv"', "falta «hasta»"),
    ('[[productos]]\nbusco = "!!"\nhasta = 1', "falta «busco»"),
    ('[[productos]]\nbusco = "tv"\nhasta = "500"', "sin comillas"),
    ('[[productos]]\nbusco = "tv"\nasta = 500', "¿Quisiste poner «hasta»?"),
    ('[[productos]]\nbusco = "tv"\nhasta = 5\ndesde = 9', "menor"),
    ('[[productos]]\nbusco = "tv"\nhasta = 5\nsin = "x"', "corchetes"),
    ('[[productos]]\nbusco = "tv"\nhasta = 5\ntiendas = ["coto"]', "no conozco la tienda «coto»"),
    ('[productos]\nbusco = "tv"\nhasta = 5', "[[productos]]"),
    ('[[producto]]\nbusco = "tv"', "¿Quisiste poner «productos»?"),
    ('productos = [1]', "mal escrito"),
    ('[[juegos]]\nhasta = 5', "falta «nombre»"),
    ('[[fechas]]\nque = "x"\ncuando = "2027/1/15"', "15/01/2027"),
    ('[[fechas]]\nque = "x"\ncuando = "31/02/2027"', "15/01/2027"),
    ('[[fechas]]\nque = "x"\ncuando = 2027-01-15\nrepetir = "siempre"', "todos los meses"),
    ('[ajustes]\nsilencio = [25, 8]', "dos horas"),
    ('[ajustes]\nferiados = "si"', "true o false"),
])
def test_los_errores_se_explican(texto, pista):
    with pytest.raises(ErrorDeLista) as error:
        leer(texto)
    assert pista in str(error.value)
