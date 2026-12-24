"""Avisa por productos nuevos y por bajas de precio reales."""

import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from .avisos import Aviso, Resultado
from .memoria import anotar_precio, precio_habitual
from .red import ErrorDeRed
from .texto import contiene, es_accesorio, normalizar, pesos
from .tiendas import TIENDAS, buscar

SECCION = "🛒 Productos"
MAXIMO = 5         # por búsqueda y por mensaje, para no inundar
OTRA_BAJA = 0.95   # una baja ya avisada se repite solo si cae otro 5 %


def firma(producto):
    """Si cambia lo que se busca, se empieza de nuevo con un resumen."""
    return json.dumps([normalizar(producto.busco), producto.desde, producto.hasta,
                       sorted(normalizar(s) for s in producto.sin)], ensure_ascii=False)


def coincide(oferta, producto):
    return (contiene(oferta.nombre, producto.busco)
            and not es_accesorio(oferta.nombre, producto.busco)
            and not any(contiene(oferta.nombre, s) for s in producto.sin))


def _sin_gemelos(ofertas):
    """El mismo producto en otro color no merece otro renglón."""
    unicas = {}
    for oferta in sorted(ofertas, key=lambda o: o.precio):
        unicas.setdefault((oferta.tienda, normalizar(oferta.nombre)), oferta)
    return list(unicas.values())


def _baja(oferta, ficha, hoy, minima):
    """Texto de la baja, o None si no corresponde avisar."""
    habitual, dias = precio_habitual(ficha, hoy)
    if habitual is None:
        return None
    if oferta.precio > habitual * (1 - minima / 100):
        if oferta.precio > habitual * (1 - minima / 200):
            ficha["avisado"] = None  # volvió a su precio: la próxima baja es otra
        return None
    if ficha["avisado"] is not None and oferta.precio > ficha["avisado"] * OTRA_BAJA:
        return None
    ficha["avisado"] = oferta.precio
    real = round((1 - oferta.precio / habitual) * 100)
    lapso = "Ayer costaba" if dias == 1 else f"En los últimos {dias} días costaba"
    texto = f"Bajó {real} %. {lapso} {pesos(habitual)}."
    if oferta.tachado > oferta.precio:
        anunciado = round((1 - oferta.precio / oferta.tachado) * 100)
        if anunciado >= real + 10:
            texto += f" La tienda anuncia {anunciado} %."
    return texto


def _renglon(oferta, detalle=""):
    return Aviso(SECCION, f"{oferta.nombre}: {pesos(oferta.precio)} en {TIENDAS[oferta.tienda][0]}",
                 detalle, oferta.enlace)


def _revisar_uno(producto, por_tienda, memoria, hoy, minima):
    vistas = memoria["busquedas"].setdefault(firma(producto), {})
    estrena = not vistas and bool(por_tienda)
    iniciales, nuevas, bajas, quedaron = [], [], [], False
    for tienda, (ofertas, cortado) in por_tienda.items():
        primera = tienda not in vistas
        datos = vistas.setdefault(tienda, {"vistos": {}, "tope": None})
        for oferta in ofertas:
            if not coincide(oferta, producto):
                continue
            ficha = anotar_precio(memoria, oferta.clave, oferta.precio, hoy)
            texto = None if primera else _baja(oferta, ficha, hoy, minima)
            if primera:
                iniciales.append(oferta)
            elif oferta.clave not in datos["vistos"]:
                # Más allá del tope no se había mirado: no se sabe si es nuevo
                if datos["tope"] is None or oferta.precio < datos["tope"]:
                    nuevas.append(oferta)
            elif texto:
                bajas.append((oferta, texto))
            datos["vistos"][oferta.clave] = hoy.isoformat()
        datos["tope"] = max(o.precio for o in ofertas) if cortado and ofertas else None
        quedaron |= cortado

    avisos = []
    if estrena and not iniciales:
        avisos.append(Aviso(SECCION, f"Empecé a buscar «{producto.busco}»: todavía no hay nada",
                            f"Te escribo cuando aparezca algo hasta {pesos(producto.hasta)}."))
    if iniciales:
        unicas = _sin_gemelos(iniciales)
        cuantas = "hay 1 que coincide" if len(unicas) == 1 else f"hay {len(unicas)} que coinciden"
        detalle = "Los más baratos:" if len(unicas) > 3 else ""
        if quedaron:
            detalle = "Son muchos y no los miro todos: conviene ser más preciso o poner «desde». " + detalle
        avisos.append(Aviso(SECCION, f"Empecé a buscar «{producto.busco}»: {cuantas}", detalle.strip()))
        avisos += [_renglon(o) for o in unicas[:3]]
    nuevas = _sin_gemelos(nuevas)
    avisos += [_renglon(o, f"Nuevo en tu búsqueda «{producto.busco}».") for o in nuevas[:MAXIMO]]
    bajas.sort(key=lambda b: b[0].precio)
    avisos += [_renglon(o, texto) for o, texto in bajas[:MAXIMO]]
    resto = max(len(nuevas) - MAXIMO, 0) + max(len(bajas) - MAXIMO, 0)
    if resto:
        avisos.append(Aviso(SECCION, f"Y {resto} más de «{producto.busco}»"))
    return avisos


def revisar(productos, memoria, hoy, pedir, minima=10):
    resultado = Resultado()
    encontrado = defaultdict(dict)  # número de búsqueda → tienda → ofertas
    por_tienda = defaultdict(list)
    for n, producto in enumerate(productos):
        for tienda in producto.tiendas:
            por_tienda[tienda].append((n, producto))

    def recorrer(tienda):
        """Una consulta por vez a cada tienda; tiendas distintas, en paralelo."""
        hechas = []
        try:
            for n, p in por_tienda[tienda]:
                hechas.append((n, buscar(tienda, p.busco, p.desde, p.hasta, pedir)))
        except ErrorDeRed as error:
            return tienda, hechas, str(error)
        return tienda, hechas, None

    if por_tienda:
        with ThreadPoolExecutor(len(por_tienda)) as grupo:
            for tienda, hechas, falla in grupo.map(recorrer, list(por_tienda)):
                for n, ofertas in hechas:
                    encontrado[n][tienda] = ofertas
                if falla:
                    resultado.fallas[TIENDAS[tienda][0]] = falla
                else:
                    resultado.bien.add(TIENDAS[tienda][0])

    for n, producto in enumerate(productos):
        resultado.avisos += _revisar_uno(producto, encontrado[n], memoria, hoy, minima)
    vigentes = {firma(p) for p in productos}
    memoria["busquedas"] = {f: v for f, v in memoria["busquedas"].items() if f in vigentes}
    return resultado
