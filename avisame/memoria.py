"""Lo que el programa recuerda entre una corrida y la siguiente."""

import json
import os
from datetime import date, timedelta
from pathlib import Path

VERSION = 1


def vacia():
    return {"version": VERSION, "busquedas": {}, "precios": {}, "juegos": {}, "fechas": {}, "fallas": {}}


def leer(ruta):
    ruta = Path(ruta)
    if not ruta.exists():
        return vacia()
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if datos.get("version") != VERSION:
        raise ValueError(f"{ruta.name} es de otra versión del programa")
    return vacia() | datos


def guardar(ruta, memoria):
    ruta = Path(ruta)
    nueva = ruta.with_name(ruta.name + ".nueva")
    nueva.write_text(json.dumps(memoria, ensure_ascii=False, separators=(",", ":"), sort_keys=True),
                     encoding="utf-8")
    os.replace(nueva, ruta)  # si se corta a la mitad, queda la anterior entera


def limpiar(memoria, hoy, dias=180):
    """Olvida lo que no aparece hace medio año, para que el archivo no crezca siempre."""
    limite = (hoy - timedelta(days=dias)).isoformat()
    memoria["precios"] = {k: v for k, v in memoria["precios"].items() if v["visto"] >= limite}
    for por_tienda in memoria["busquedas"].values():
        for datos in por_tienda.values():
            datos["vistos"] = {k: v for k, v in datos["vistos"].items() if v >= limite}
    memoria["fechas"] = {k: v for k, v in memoria["fechas"].items() if v >= limite}


def anotar_precio(memoria, clave, precio, hoy):
    """Guarda solo los cambios: [[desde qué día, precio], ...]."""
    ficha = memoria["precios"].setdefault(clave, {"cambios": [], "avisado": None})
    ficha["visto"] = hoy.isoformat()
    cambios = ficha["cambios"]
    if cambios and cambios[-1][0] == hoy.isoformat():
        cambios[-1][1] = precio
        if len(cambios) > 1 and cambios[-2][1] == precio:
            cambios.pop()
    elif not cambios or cambios[-1][1] != precio:
        cambios.append([hoy.isoformat(), precio])
    return ficha


def precio_habitual(ficha, hoy, ventana=60):
    """Mediana de los precios de cada día anterior a hoy. Devuelve (precio, días mirados)."""
    cambios = [(date.fromisoformat(d), p) for d, p in ficha["cambios"]]
    inicio = max(cambios[0][0], hoy - timedelta(days=ventana))
    diarios, n = [], 0
    dia = inicio
    while dia < hoy:
        while n + 1 < len(cambios) and cambios[n + 1][0] <= dia:
            n += 1
        diarios.append(cambios[n][1])
        dia += timedelta(days=1)
    if not diarios:
        return None, 0
    return sorted(diarios)[len(diarios) // 2], len(diarios)
