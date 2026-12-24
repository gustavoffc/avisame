"""Una corrida: leer la lista, revisar todo, avisar y recordar."""

import argparse
import copy
import html
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config, fechas, juegos, memoria, productos, telegram
from .avisos import Aviso, Resultado
from .red import pedir_json

ARGENTINA = timezone(timedelta(hours=-3))
SECCION = "⚙️ Avisame"
PACIENCIA = timedelta(hours=24)


def en_silencio(hora, silencio):
    if not silencio or silencio[0] == silencio[1]:
        return False
    desde, hasta = silencio
    return desde <= hora < hasta if desde < hasta else hora >= desde or hora < hasta


def _fallas(resultado, recuerdo, ahora):
    """Avisa una vez si algo lleva un día caído, y otra cuando vuelve."""
    fallas, avisos = recuerdo["fallas"], []
    for fuente, motivo in resultado.fallas.items():
        ficha = fallas.setdefault(fuente, {"desde": ahora.isoformat(), "avisado": False})
        if not ficha["avisado"] and ahora - datetime.fromisoformat(ficha["desde"]) >= PACIENCIA:
            ficha["avisado"] = True
            avisos.append(Aviso(SECCION, f"Hace un día que no puedo leer {fuente}",
                                f"{motivo[0].upper()}{motivo[1:]}. Lo demás sigue andando."))
    for fuente in resultado.bien:
        if fallas.pop(fuente, {}).get("avisado"):
            avisos.append(Aviso(SECCION, f"{fuente} volvió a funcionar"))
    # Lo que ya no se consulta no tiene por qué seguir figurando como caído
    recuerdo["fallas"] = {f: v for f, v in fallas.items() if f in resultado.fallas}
    return avisos


def revisar(lista, recuerdo, ahora, pedir):
    hoy = ahora.date()
    resultado = Resultado()
    resultado.sumar(productos.revisar(lista.productos, recuerdo, hoy, pedir, lista.baja_minima))
    resultado.sumar(juegos.revisar(lista.juegos, recuerdo, pedir))
    resultado.sumar(fechas.revisar(lista.fechas, lista.feriados, recuerdo, hoy, pedir))
    resultado.avisos += _fallas(resultado, recuerdo, ahora)
    memoria.limpiar(recuerdo, hoy)
    return resultado


def _mostrar(mensajes):
    for mensaje in mensajes:
        print(html.unescape(re.sub(r"<[^>]+>", "", mensaje)), end="\n\n")


def _buscar_chat(clave):
    encontrados = telegram.chats(clave)
    if not encontrados:
        print("Falta TELEGRAM_CHAT. Escribile «hola» a tu bot en Telegram y volvé a correr esto.")
    else:
        print("Falta TELEGRAM_CHAT. Le escribieron a tu bot:")
        for numero, nombre in encontrados:
            print(f"  {nombre}: {numero}")
        print("Guardá tu número como TELEGRAM_CHAT.")
    return 1


def correr(opciones, ahora, pedir=pedir_json, enviar=telegram.enviar, entorno=os.environ):
    clave = entorno.get("TELEGRAM_CLAVE", "").strip()
    chat = entorno.get("TELEGRAM_CHAT", "").strip()
    if not opciones.mostrar:
        if not clave:
            print("Falta TELEGRAM_CLAVE, la clave que te dio @BotFather. Para probar sin Telegram, usá --mostrar.")
            return 1
        if not chat:
            return _buscar_chat(clave)

    recuerdo = memoria.leer(opciones.memoria)
    try:
        ruta = Path(opciones.lista)
        if not ruta.exists():
            raise config.ErrorDeLista(f"No encuentro {ruta.name}.")
        lista = config.leer(ruta.read_text(encoding="utf-8"))
    except (config.ErrorDeLista, UnicodeDecodeError) as error:
        texto = str(error) if isinstance(error, config.ErrorDeLista) else "Guardá el archivo como UTF-8."
        print(f"Hay algo para corregir en tu lista. {texto}")
        if not opciones.mostrar and recuerdo.get("error_de_lista") != texto:
            enviar(telegram.armar([Aviso(SECCION, "Hay algo para corregir en tu lista", texto)]), clave, chat)
            memoria.guardar(opciones.memoria, recuerdo | {"error_de_lista": texto})
        return 1
    recuerdo.pop("error_de_lista", None)

    if not opciones.ya and not opciones.mostrar and en_silencio(ahora.hour, lista.silencio):
        print("Es hora de silencio: reviso más tarde.")
        return 0

    nuevo = copy.deepcopy(recuerdo)
    resultado = revisar(lista, nuevo, ahora, pedir)
    mensajes = telegram.armar(resultado.avisos)
    for fuente, motivo in resultado.fallas.items():
        print(f"{fuente}: {motivo}.")
    if opciones.mostrar:
        _mostrar(mensajes)
    elif mensajes:
        enviar(mensajes, clave, chat)
    if not opciones.mostrar:
        memoria.guardar(opciones.memoria, nuevo)  # después de enviar: mejor repetir que perder
    # Sin nombres ni precios: el registro de GitHub no tiene por qué contar qué buscás
    cuantos = len(resultado.avisos)
    print(f"Listo: {cuantos} aviso{'' if cuantos == 1 else 's'}.")
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    partes = argparse.ArgumentParser(prog="avisame", description="Avisos de productos, juegos y fechas por Telegram.")
    partes.add_argument("lista", nargs="?", default="avisos.toml", help="tu lista (avisos.toml)")
    partes.add_argument("--memoria", default="memoria.json", help="dónde recordar lo ya visto")
    partes.add_argument("--mostrar", action="store_true", help="mostrar los avisos acá, sin mandar ni recordar nada")
    partes.add_argument("--ya", action="store_true", help="revisar aunque sea hora de silencio")
    try:
        sys.exit(correr(partes.parse_args(), datetime.now(ARGENTINA)))
    except (telegram.ErrorDeTelegram, ValueError) as error:
        print(error)
        sys.exit(1)


if __name__ == "__main__":
    main()
