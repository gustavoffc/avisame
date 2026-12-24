"""Avisa antes de las fechas propias y de los feriados."""

import calendar
from datetime import date, timedelta

from .avisos import Aviso, Resultado
from .red import ErrorDeRed
from .texto import dentro_de, fecha_larga

SECCION = "📅 Fechas"
FUENTE = "Feriados"
UN_DIA = timedelta(days=1)


def _en_mes(anio, mes, dia):
    """El 31 en un mes de 30 días pasa al último día."""
    return date(anio, mes, min(dia, calendar.monthrange(anio, mes)[1]))


def proxima(fecha, hoy):
    """La próxima vez que ocurre, o None si ya pasó y no se repite."""
    cuando = fecha.cuando
    if cuando >= hoy or not fecha.repetir:
        return cuando if cuando >= hoy else None
    if fecha.repetir == "año":
        este = _en_mes(hoy.year, cuando.month, cuando.day)
        return este if este >= hoy else _en_mes(hoy.year + 1, cuando.month, cuando.day)
    este = _en_mes(hoy.year, hoy.month, cuando.day)
    if este >= hoy:
        return este
    anio, mes = (hoy.year + 1, 1) if hoy.month == 12 else (hoy.year, hoy.month + 1)
    return _en_mes(anio, mes, cuando.day)


def _toca(memoria, nombre, cuando, avisar, hoy):
    """Avisa una vez por cada anticipación, aunque se haya perdido una corrida."""
    faltan = (cuando - hoy).days
    cumplidas = [a for a in avisar if faltan <= a]
    if faltan < 0 or not cumplidas:
        return False
    clave = f"{nombre}|{cuando.isoformat()}|{min(cumplidas)}"
    if clave in memoria["fechas"]:
        return False
    memoria["fechas"][clave] = cuando.isoformat()
    return True


def descansos(feriados):
    """Junta feriados seguidos y el fin de semana pegado: (primer día, último, nombres)."""
    nombres = {}
    for feriado in feriados:
        nombres.setdefault(date.fromisoformat(feriado["fecha"]), feriado["nombre"])
    libre = lambda dia: dia in nombres or dia.weekday() >= 5
    grupos, usados = [], set()
    for dia in sorted(nombres):
        if dia in usados:
            continue
        inicio = fin = dia
        while libre(inicio - UN_DIA):
            inicio -= UN_DIA
        while libre(fin + UN_DIA):
            fin += UN_DIA
        dentro = [d for d in sorted(nombres) if inicio <= d <= fin]
        usados.update(dentro)
        grupos.append((inicio, fin, list(dict.fromkeys(nombres[d] for d in dentro))))
    return grupos


def _de_feriados(memoria, hoy, pedir):
    anios = {hoy.year, (hoy + timedelta(days=10)).year}
    feriados = []
    for anio in sorted(anios):
        feriados += pedir(f"https://api.argentinadatos.com/v1/feriados/{anio}")
    avisos = []
    for inicio, fin, nombres in descansos(feriados):
        dias = (fin - inicio).days + 1
        if dias == 2:
            continue  # cayó en fin de semana: no cambia nada
        if _toca(memoria, "feriado", inicio, [7, 1], hoy):
            titulo = " y ".join(nombres)
            if dias == 1:
                detalle = f"{dentro_de((inicio - hoy).days)}: {fecha_larga(inicio)}."
            else:
                detalle = (f"{dentro_de((inicio - hoy).days)}: {dias} días seguidos, "
                           f"del {fecha_larga(inicio)} al {fecha_larga(fin)}.")
            avisos.append(Aviso(SECCION, titulo, detalle))
    return avisos


def revisar(fechas, feriados, memoria, hoy, pedir):
    resultado = Resultado()
    for fecha in fechas:
        cuando = proxima(fecha, hoy)
        if cuando and _toca(memoria, fecha.que, cuando, fecha.avisar, hoy):
            resultado.avisos.append(Aviso(SECCION, fecha.que,
                                          f"{dentro_de((cuando - hoy).days)}: {fecha_larga(cuando)}."))
    if feriados:
        try:
            resultado.avisos += _de_feriados(memoria, hoy, pedir)
            resultado.bien.add(FUENTE)
        except ErrorDeRed as error:
            resultado.fallas[FUENTE] = str(error)
        except (KeyError, TypeError, ValueError):
            resultado.fallas[FUENTE] = "cambió la forma de sus datos"
    return resultado
