import json
import os
import shutil
import subprocess
from argparse import Namespace
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from conftest import Internet, producto

from avisame import memoria, telegram
from avisame.__main__ import ARGENTINA, correr, en_silencio
from avisame.avisos import Aviso

RAIZ = Path(__file__).parent.parent
LISTA = '[[productos]]\nbusco = "auricular"\nhasta = 50000\ntiendas = ["jumbo"]\n[ajustes]\nferiados = false\n'
ENTORNO = {"TELEGRAM_CLAVE": "c", "TELEGRAM_CHAT": "1"}
BIEN = Internet(jumbo=[producto(1, "Auricular <A&B>", 30000)])
AHORA = datetime(2027, 1, 4, 11, tzinfo=ARGENTINA)


@pytest.fixture
def corrida(tmp_path):
    (tmp_path / "avisos.toml").write_text(LISTA, encoding="utf-8")
    enviados = []

    def hacer(horas=0, pedir=BIEN, enviar=lambda m, *_: enviados.extend(m), **cambios):
        opciones = Namespace(lista=tmp_path / "avisos.toml", memoria=tmp_path / "memoria.json",
                             mostrar=False, ya=False)
        vars(opciones).update(cambios)
        enviados.clear()
        codigo = correr(opciones, AHORA + timedelta(hours=horas), pedir, enviar, ENTORNO)
        return codigo, "\n".join(enviados)

    hacer.carpeta = tmp_path
    return hacer


def test_manda_recuerda_y_no_repite(corrida):
    assert "Auricular &lt;A&amp;B&gt;: $30.000" in corrida()[1]
    assert corrida(3) == (0, "")


def test_si_telegram_falla_se_reintenta(corrida):
    def falla(*_):
        raise telegram.ErrorDeTelegram("no respondió")
    with pytest.raises(telegram.ErrorDeTelegram):
        corrida(enviar=falla)
    assert "Auricular" in corrida(3)[1]


def test_mostrar_no_manda_ni_recuerda(corrida, capsys):
    assert corrida(mostrar=True) == (0, "")
    assert "Auricular <A&B>: $30.000" in capsys.readouterr().out
    assert not (corrida.carpeta / "memoria.json").exists()


def test_el_registro_no_cuenta_que_buscas(corrida, capsys):
    corrida()
    assert "uricular" not in capsys.readouterr().out


def test_silencio(corrida):
    assert corrida(14) == (0, "")          # 1 de la mañana
    assert "Auricular" in corrida(14, ya=True)[1]
    assert [h for h in range(24) if en_silencio(h, (23, 8))] == [0, 1, 2, 3, 4, 5, 6, 7, 23]
    assert [h for h in range(24) if en_silencio(h, (1, 3))] == [1, 2]
    assert not any(en_silencio(h, ()) for h in range(24))


def test_una_falla_se_avisa_al_dia_y_una_vez(corrida):
    caida = Internet(jumbo="no respondió")
    assert corrida(0, caida)[1] == ""
    assert corrida(9, caida)[1] == ""
    assert "Hace un día que no puedo leer Jumbo" in corrida(24, caida)[1]
    assert corrida(27, caida)[1] == ""
    assert "Jumbo volvió a funcionar" in corrida(30)[1]


def test_una_falla_corta_no_se_acumula(corrida):
    caida = Internet(jumbo="no respondió")
    corrida(0, caida)
    corrida(3)
    assert corrida(26, caida)[1] == ""


def test_lista_mal_escrita_avisa_una_vez(corrida):
    lista = corrida.carpeta / "avisos.toml"
    lista.write_text("[[productos]]\nbusco = tv", encoding="utf-8")
    codigo, enviado = corrida()
    assert codigo == 1 and "línea 2" in enviado
    assert corrida(3) == (1, "")
    lista.write_text(LISTA, encoding="utf-8")
    assert "Auricular" in corrida(6)[1]


def test_memoria_rota_corta_en_vez_de_empezar_de_cero(corrida):
    (corrida.carpeta / "memoria.json").write_text("{", encoding="utf-8")
    with pytest.raises(ValueError):
        corrida()


def test_memoria_olvida_lo_viejo():
    recuerdo = memoria.vacia()
    memoria.anotar_precio(recuerdo, "viejo", 1, AHORA.date() - timedelta(days=200))
    memoria.anotar_precio(recuerdo, "nuevo", 1, AHORA.date())
    memoria.limpiar(recuerdo, AHORA.date())
    assert list(recuerdo["precios"]) == ["nuevo"]


def test_mensajes_largos_se_parten_entre_avisos():
    avisos = [Aviso("🛒 Productos", f"Producto {n} " + "x" * 80, "detalle", "https://t/a?b=1&c=2") for n in range(90)]
    mensajes = telegram.armar(avisos + [Aviso("📅 Fechas", "Final")])
    assert len(mensajes) > 1 and all(len(m) <= 4096 for m in mensajes)
    assert all(m.startswith("<b>🛒") and m.count("<a ") == m.count("</a>") for m in mensajes)
    assert sum(m.count("• ") for m in mensajes) == 91
    assert telegram.armar([]) == []


def test_error_de_telegram_no_muestra_la_clave():
    with pytest.raises(telegram.ErrorDeTelegram) as error:
        telegram.enviar(["x"], "secreta", "1", Internet(telegram="respondió con error 401"))
    assert "secreta" not in str(error.value) and "TELEGRAM_CLAVE" in str(error.value)


@pytest.mark.skipif(os.name == "nt" and not Path("C:/Program Files/Git/bin/bash.exe").exists(), reason="sin bash")
def test_la_accion_guarda_la_memoria_en_su_rama(tmp_path):
    """Con repositorios de verdad y un avisame de mentira que cuenta las corridas."""
    bash = "C:/Program Files/Git/bin/bash.exe" if os.name == "nt" else "bash"
    accion = tmp_path / "accion"
    (accion / "avisame").mkdir(parents=True)
    shutil.copy(RAIZ / "accion.sh", accion)
    (accion / "avisame/__init__.py").write_text("")
    (accion / "avisame/__main__.py").write_text(
        "import json, pathlib, sys\nruta = pathlib.Path(sys.argv[-1])\n"
        "n = json.loads(ruta.read_text())['n'] if ruta.exists() else 0\n"
        "if '--igual' not in sys.argv: ruta.write_text(json.dumps({'n': n + 1}))\n"
        "sys.exit(1 if '--falla' in sys.argv else 0)\n")
    git = lambda *partes, en=tmp_path: subprocess.run(
        ["git", "-c", "safe.directory=*", *partes], cwd=en, check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q", "--bare", "remoto.git")
    git("init", "-q", "copia")
    copia = tmp_path / "copia"
    git("-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q", "--allow-empty", "-m", "x", en=copia)
    git("remote", "add", "origin", "../remoto.git", en=copia)
    temporal = tmp_path / "temporal"
    temporal.mkdir()
    entorno = os.environ | {"RUNNER_TEMP": temporal.as_posix(), "PYTHON": "python"}
    correr_accion = lambda *partes: subprocess.run(
        [bash, (accion / "accion.sh").as_posix(), "avisos.toml", *partes], cwd=copia, env=entorno).returncode
    leer = lambda: json.loads(git("show", "memoria:memoria.json", en=tmp_path / "remoto.git"))["n"]

    assert correr_accion() == 0 and leer() == 1
    assert correr_accion() == 0 and leer() == 2
    assert correr_accion("--falla") == 1 and leer() == 3   # aunque falle, guarda lo que haya
    antes = git("rev-parse", "memoria", en=tmp_path / "remoto.git")
    assert correr_accion("--igual") == 0
    assert git("rev-parse", "memoria", en=tmp_path / "remoto.git") == antes
    assert git("rev-list", "--count", "memoria", en=tmp_path / "remoto.git") == "1"
    git("remote", "set-url", "origin", "../no-existe.git", en=copia)
    assert correr_accion() == 1                              # sin conexión no pisa nada
