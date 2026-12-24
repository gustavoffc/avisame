from datetime import date

import pytest
from conftest import Internet

from avisame import fechas, juegos
from avisame.config import Fecha, Juego


def steam(final, inicial=1000, nombre="Hollow Knight"):
    precio = {"price_overview": {"currency": "USD", "initial": inicial, "final": final}} if final else []
    return Internet(storesearch={"items": [{"type": "app", "id": 7, "name": nombre + " 2"},
                                           {"type": "app", "id": 5, "name": nombre}]},
                    appdetails=lambda url: {n: {"success": True, "data": precio} for n in ("5", "7")})


def titulos(resultado):
    return [a.titulo for a in resultado.avisos]


def test_juego_con_tope(recuerdo):
    lista = [Juego("hollow knight", hasta=5)]
    assert titulos(juegos.revisar(lista, recuerdo, steam(1000))) == ["Empecé a mirar Hollow Knight: USD 10,00"]
    assert titulos(juegos.revisar(lista, recuerdo, steam(700))) == []
    assert titulos(juegos.revisar(lista, recuerdo, steam(500))) == ["Hollow Knight está a USD 5,00"]
    assert titulos(juegos.revisar(lista, recuerdo, steam(500))) == []
    assert titulos(juegos.revisar(lista, recuerdo, steam(400))) == ["Hollow Knight está a USD 4,00"]
    assert titulos(juegos.revisar(lista, recuerdo, steam(1000))) == []
    assert titulos(juegos.revisar(lista, recuerdo, steam(500))) == ["Hollow Knight está a USD 5,00"]


def test_juego_sin_tope_avisa_cualquier_descuento(recuerdo):
    aviso, = juegos.revisar([Juego("Hollow Knight")], recuerdo, steam(750)).avisos
    assert aviso.detalle == "Está 25 % más barato: antes USD 10,00."


def test_juego_gratis_y_juego_inexistente(recuerdo):
    assert "Empecé a mirar" in titulos(juegos.revisar([Juego("Hollow Knight")], recuerdo, steam(None)))[0]
    lista = [Juego("Zzz")]
    nada = Internet(storesearch={"items": []})
    assert titulos(juegos.revisar(lista, recuerdo, nada)) == ["No encontré «Zzz» en Steam"]
    assert titulos(juegos.revisar(lista, recuerdo, nada)) == []


@pytest.mark.parametrize("respuesta", ["no respondió", {}, None])
def test_steam_caido_no_pierde_lo_recordado(recuerdo, respuesta):
    lista = [Juego("Hollow Knight", hasta=5)]
    juegos.revisar(lista, recuerdo, steam(500))
    antes = str(recuerdo)
    assert "Steam" in juegos.revisar(lista, recuerdo, Internet(appdetails=respuesta)).fallas
    assert str(recuerdo) == antes


def test_fecha_avisa_una_vez_por_anticipacion(recuerdo):
    lista = [Fecha("Final de Redes", date(2027, 2, 20), [1, 7])]
    avisados = [d for d in range(1, 25)
                if fechas.revisar(lista, False, recuerdo, date(2027, 2, d), None).avisos]
    assert avisados == [13, 19]


def test_fecha_cargada_tarde_o_corrida_perdida(recuerdo):
    lista = [Fecha("Final", date(2027, 2, 20), [1, 7])]
    aviso, = fechas.revisar(lista, False, recuerdo, date(2027, 2, 16), None).avisos
    assert aviso.detalle == "Faltan 4 días: sábado 20 de febrero."


@pytest.mark.parametrize("cuando, repetir, hoy, esperada", [
    (date(2026, 1, 31), "mes", date(2027, 2, 5), date(2027, 2, 28)),
    (date(2026, 1, 10), "mes", date(2026, 12, 15), date(2027, 1, 10)),
    (date(2026, 1, 10), "mes", date(2026, 12, 10), date(2026, 12, 10)),
    (date(2024, 2, 29), "año", date(2027, 1, 1), date(2027, 2, 28)),
    (date(2020, 3, 5), "año", date(2027, 3, 6), date(2028, 3, 5)),
    (date(2020, 3, 5), "", date(2027, 3, 6), None),
    (date(2028, 3, 5), "mes", date(2027, 3, 6), date(2028, 3, 5)),
])
def test_repeticiones(cuando, repetir, hoy, esperada):
    assert fechas.proxima(Fecha("x", cuando, [1], repetir), hoy) == esperada


def test_feriados_pegados_al_fin_de_semana_van_juntos(recuerdo):
    carnaval = [{"fecha": "2027-02-08", "nombre": "Carnaval"}, {"fecha": "2027-02-09", "nombre": "Carnaval"},
                {"fecha": "2027-05-01", "nombre": "Día del Trabajador"}]
    internet = Internet(feriados=carnaval)
    aviso, = fechas.revisar([], True, recuerdo, date(2027, 1, 30), internet).avisos
    assert aviso.titulo == "Carnaval"
    assert aviso.detalle == "Faltan 7 días: 4 días seguidos, del sábado 6 de febrero al martes 9 de febrero."
    # El 1 de mayo de 2027 cae sábado: no hay nada que avisar
    assert fechas.revisar([], True, recuerdo, date(2027, 4, 30), internet).avisos == []


def test_feriado_de_anio_nuevo_se_ve_desde_diciembre(recuerdo):
    internet = Internet(**{"2026": [], "2027": [{"fecha": "2027-01-01", "nombre": "Año nuevo"}]})
    assert titulos(fechas.revisar([], True, recuerdo, date(2026, 12, 28), internet)) == ["Año nuevo"]
