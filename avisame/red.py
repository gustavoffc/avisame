"""Pedidos a las APIs, con reintentos y errores entendibles."""

import json
import time
import urllib.error
import urllib.request

AGENTE = "avisame/0.1"
REINTENTABLES = {429, 500, 502, 503, 504}


class ErrorDeRed(Exception):
    """La API no respondió o respondió algo que no se entiende."""


def pedir_json(url, datos=None, intentos=3, espera=2):
    cabeceras = {"User-Agent": AGENTE, "Accept": "application/json"}
    cuerpo = None
    if datos is not None:
        cuerpo = json.dumps(datos).encode()
        cabeceras["Content-Type"] = "application/json"
    for intento in range(1, intentos + 1):
        try:
            pedido = urllib.request.Request(url, data=cuerpo, headers=cabeceras)
            with urllib.request.urlopen(pedido, timeout=25) as respuesta:
                return json.loads(respuesta.read())
        except urllib.error.HTTPError as error:
            falla = f"respondió con error {error.code}"
            if error.code not in REINTENTABLES:
                raise ErrorDeRed(falla) from None
        except ValueError:
            raise ErrorDeRed("respondió algo que no es JSON") from None
        except OSError:
            # No se incluye el detalle: podría traer la dirección con la clave del bot
            falla = "no respondió"
        if intento < intentos:
            time.sleep(espera * intento)
    raise ErrorDeRed(falla)
