import re

import pytest
from conftest import Internet, producto

from avisame import productos
from avisame.config import Producto
from avisame.texto import contiene, es_accesorio

BUSCO = [Producto("auriculares bluetooth", 50000, tiendas=["jumbo"])]


def titulos(resultado):
    return [a.titulo for a in resultado.avisos]


def revisar(recuerdo, dia, *encontrados, busco=BUSCO):
    return productos.revisar(busco, recuerdo, dia, Internet(jumbo=list(encontrados)))


@pytest.mark.parametrize("nombre, buscado, esperado", [
    ("Auricular Bluetooth Sony Negro", "auriculares bluetooth", True),
    ("AURICULARES INALÁMBRICOS", "auricular inalambrico", True),
    ("Auricular con cable", "auriculares bluetooth", False),
    ("Disco SSD 480GB Kingston", "disco ssd 480 gb", True),
    ("Disco SSD 240GB Kingston", "disco ssd 480 gb", False),
    ("Sillón de un cuerpo", "sillas", False),
    ("Funda para notebooks", "notebook", True),
    ("Smart TV 50 pulgadas", "tv 50", True),
    ("Smart TV 500 canales", "tv 50", False),
])
def test_coincidencias(nombre, buscado, esperado):
    assert contiene(nombre, buscado) is esperado


@pytest.mark.parametrize("nombre, buscado, esperado", [
    ("Molde de silicona para freidora de aire", "freidora de aire", True),
    ("Memoria 16GB DDR4 para Notebook", "notebook 16gb", True),
    ("Bolso p/ notebook", "notebook", True),
    ("Freidora de aire para 4 personas", "freidora de aire", False),
    ("Auriculares bluetooth para celular", "auriculares bluetooth", False),
    ("Funda para notebook", "funda para notebook", False),
    ("Notebook 16GB", "notebook 16gb", False),
])
def test_accesorios(nombre, buscado, esperado):
    assert es_accesorio(nombre, buscado) is esperado


def test_el_resumen_de_otra_busqueda_no_se_come_una_baja(recuerdo, dia):
    """Un producto ya conocido que baja el mismo día en que se agrega otra búsqueda."""
    otra = [Producto("auricular sony", 50000, tiendas=["jumbo"])]
    revisar(recuerdo, dia(0), producto(1, "Auricular bluetooth Sony", 40000))
    resultado = revisar(recuerdo, dia(1), producto(1, "Auricular bluetooth Sony", 30000), busco=otra + BUSCO)
    assert any("Bajó 25 %" in a.detalle for a in resultado.avisos)


def test_primera_vez_manda_un_resumen_y_despues_calla(recuerdo, dia):
    varios = [producto(n, f"Auricular bluetooth {n}", 20000 + n) for n in range(10)]
    assert "hay 10 que coinciden" in titulos(revisar(recuerdo, dia(0), *varios))[0]
    assert len(titulos(revisar(recuerdo, dia(0), *varios))) == 0


def test_primera_vez_sin_resultados_lo_dice_y_avisa_el_primero(recuerdo, dia):
    assert "todavía no hay nada" in titulos(revisar(recuerdo, dia(0)))[0]
    assert revisar(recuerdo, dia(1)).avisos == []
    assert len(titulos(revisar(recuerdo, dia(2), producto(1, "Auricular bluetooth", 30000)))) == 1


def test_avisa_lo_nuevo_una_sola_vez(recuerdo, dia):
    viejo, nuevo = producto(1, "Auricular bluetooth A", 30000), producto(2, "Auricular bluetooth B", 25000)
    revisar(recuerdo, dia(0), viejo)
    assert titulos(revisar(recuerdo, dia(1), viejo, nuevo)) == ["Auricular bluetooth B: $25.000 en Jumbo"]
    assert revisar(recuerdo, dia(1), viejo, nuevo).avisos == []


def test_volver_a_tener_stock_no_es_novedad(recuerdo, dia):
    revisar(recuerdo, dia(0), producto(1, "Auricular bluetooth", 30000))
    revisar(recuerdo, dia(1), producto(1, "Auricular bluetooth", 0, stock=0))
    assert revisar(recuerdo, dia(2), producto(1, "Auricular bluetooth", 30000)).avisos == []


def test_ignora_sin_stock_excluidos_y_fuera_de_precio(recuerdo, dia):
    busco = [Producto("auriculares bluetooth", 50000, 10000, ["infantil"], ["jumbo"])]
    resultado = revisar(recuerdo, dia(0),
                        producto(1, "Auricular bluetooth A", 0),
                        producto(2, "Auricular bluetooth B", 20000, stock=0),
                        producto(3, "Auriculares bluetooth infantiles", 20000),
                        producto(4, "Auricular bluetooth C", 9000),
                        producto(5, "Auricular bluetooth D", 60000), busco=busco)
    assert "todavía no hay nada" in titulos(resultado)[0]


def test_baja_real_se_mide_contra_lo_que_costaba(recuerdo, dia):
    for n in range(5):
        revisar(recuerdo, dia(n), producto(1, "Auricular bluetooth", 40000))
    aviso, = revisar(recuerdo, dia(5), producto(1, "Auricular bluetooth", 30000, tachado=100000)).avisos
    assert aviso.detalle == "Bajó 25 %. En los últimos 5 días costaba $40.000. La tienda anuncia 70 %."


def test_precio_tachado_solo_no_alcanza(recuerdo, dia):
    revisar(recuerdo, dia(0), producto(1, "Auricular bluetooth", 40000))
    assert revisar(recuerdo, dia(1), producto(1, "Auricular bluetooth", 40000, tachado=4000000)).avisos == []


def test_subir_unos_dias_para_despues_bajar_no_engania(recuerdo, dia):
    for n in range(20):
        revisar(recuerdo, dia(n), producto(1, "Auricular bluetooth", 30000))
    for n in range(20, 25):
        revisar(recuerdo, dia(n), producto(1, "Auricular bluetooth", 45000))
    assert revisar(recuerdo, dia(25), producto(1, "Auricular bluetooth", 30000)).avisos == []


def test_no_repite_la_baja_pero_si_una_mayor_o_una_nueva(recuerdo, dia):
    def precio(n, monto):
        return len(revisar(recuerdo, dia(n), producto(1, "Auricular bluetooth", monto)).avisos)
    for n in range(10):
        precio(n, 40000)
    assert precio(10, 32000) == 1
    assert precio(11, 32000) == 0
    assert precio(11, 31500) == 0   # casi lo mismo
    assert precio(12, 28000) == 1   # bajó otro escalón
    assert precio(13, 40000) == 0
    assert precio(14, 32000) == 1   # oferta nueva


def test_si_una_tienda_falla_las_otras_siguen(recuerdo, dia):
    busco = [Producto("auricular", 50000, tiendas=["jumbo", "naldo"])]
    internet = Internet(jumbo="no respondió", naldo=[producto(1, "Auricular", 30000)])
    resultado = productos.revisar(busco, recuerdo, dia(0), internet)
    assert resultado.fallas == {"Jumbo": "no respondió"} and resultado.bien == {"Naldo"}
    assert "hay 1 que coincide" in titulos(resultado)[0]


def test_una_tienda_que_falla_no_hace_nuevo_todo_al_volver(recuerdo, dia):
    uno = producto(1, "Auricular bluetooth", 30000)
    revisar(recuerdo, dia(0), uno)
    productos.revisar(BUSCO, recuerdo, dia(1), Internet(jumbo="no respondió"))
    assert revisar(recuerdo, dia(2), uno).avisos == []


@pytest.mark.parametrize("raro", [{"error": "x"}, [{"productId": "1"}], [None], None])
def test_datos_con_otra_forma_son_una_falla_y_no_un_corte(recuerdo, dia, raro):
    resultado = productos.revisar(BUSCO, recuerdo, dia(0), Internet(jumbo=raro))
    assert resultado.fallas == {"Jumbo": "cambió la forma de sus datos"}


def test_cambiar_la_busqueda_empieza_con_resumen(recuerdo, dia):
    todo = [producto(n, f"Auricular bluetooth {n}", 20000 + n) for n in range(30)]
    revisar(recuerdo, dia(0), *todo[:5])
    otra = [Producto("auriculares bluetooth", 90000, tiendas=["jumbo"])]
    assert "Empecé a buscar" in titulos(revisar(recuerdo, dia(1), *todo, busco=otra))[0]
    assert len(recuerdo["busquedas"]) == 1


def test_muchos_nuevos_no_inundan_y_no_se_repiten(recuerdo, dia):
    revisar(recuerdo, dia(0), producto(0, "Auricular bluetooth", 30000))
    muchos = [producto(n, f"Auricular bluetooth {n}", 20000 + n) for n in range(1, 13)]
    assert titulos(revisar(recuerdo, dia(1), *muchos))[-1] == "Y 7 más de «auriculares bluetooth»"
    assert revisar(recuerdo, dia(2), *muchos).avisos == []


def test_con_demasiados_resultados_lo_que_entra_por_el_fondo_no_es_nuevo(recuerdo, dia):
    catalogo = [producto(n, f"Auricular bluetooth {n}", 10000 + n * 10) for n in range(300)]

    def tienda(url):
        desde, hasta = map(int, re.search(r"_from=(\d+)&_to=(\d+)", url).groups())
        return catalogo[desde:hasta + 1]

    internet = Internet(jumbo=tienda)
    assert "son muchos" in productos.revisar(BUSCO, recuerdo, dia(0), internet).avisos[0].detalle.lower()
    assert len(internet.pedidos) == 4
    del catalogo[:20]  # se agotan los más baratos y entran 20 desde el fondo
    assert productos.revisar(BUSCO, recuerdo, dia(1), internet).avisos == []
    catalogo.insert(0, producto(999, "Auricular bluetooth nuevo", 10050))
    assert len(productos.revisar(BUSCO, recuerdo, dia(2), internet).avisos) == 1
