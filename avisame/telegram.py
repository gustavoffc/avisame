"""Arma los mensajes y los manda por Telegram."""

from html import escape
from itertools import groupby

from .red import ErrorDeRed, pedir_json

LARGO = 4000  # Telegram acepta 4096


class ErrorDeTelegram(Exception):
    pass


def _bloque(aviso):
    titulo = escape(aviso.titulo)
    if aviso.enlace:
        titulo = f'<a href="{escape(aviso.enlace)}">{titulo}</a>'
    return f"• {titulo}" + (f"\n{escape(aviso.detalle)}" if aviso.detalle else "")


def armar(avisos):
    """Uno o más mensajes, sin cortar ningún aviso por la mitad."""
    mensajes, actual = [], ""
    for seccion, grupo in groupby(avisos, key=lambda a: a.seccion):
        encabezado = f"<b>{escape(seccion)}</b>"
        abierta = False
        for aviso in grupo:
            bloque = _bloque(aviso)
            nuevo = bloque if abierta else f"{encabezado}\n{bloque}"
            if actual and len(actual) + len(nuevo) + 2 > LARGO:
                mensajes.append(actual)
                actual = f"{encabezado}\n{bloque}"
            else:
                separador = "\n" if abierta else "\n\n"
                actual = f"{actual}{separador}{nuevo}" if actual else nuevo
            abierta = True
    return mensajes + [actual] if actual else mensajes


def enviar(mensajes, clave, chat, pedir=pedir_json):
    for mensaje in mensajes:
        try:
            pedir(f"https://api.telegram.org/bot{clave}/sendMessage",
                  {"chat_id": chat, "text": mensaje, "parse_mode": "HTML",
                   "link_preview_options": {"is_disabled": True}})
        except ErrorDeRed as error:
            pista = ""
            if "401" in str(error) or "404" in str(error):
                pista = " Revisá TELEGRAM_CLAVE."
            elif "400" in str(error) or "403" in str(error):
                pista = " Revisá TELEGRAM_CHAT y que le hayas escrito al bot."
            raise ErrorDeTelegram(f"Telegram {error}.{pista}") from None


def chats(clave, pedir=pedir_json):
    """Quiénes le escribieron al bot: [(número, nombre)]."""
    try:
        novedades = pedir(f"https://api.telegram.org/bot{clave}/getUpdates")["result"]
    except ErrorDeRed as error:
        raise ErrorDeTelegram(f"Telegram {error}. Revisá TELEGRAM_CLAVE.") from None
    vistos = {}
    for novedad in novedades:
        chat = novedad.get("message", {}).get("chat")
        if chat:
            vistos[chat["id"]] = chat.get("first_name") or chat.get("title") or "sin nombre"
    return list(vistos.items())
