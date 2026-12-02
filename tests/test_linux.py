"""Avvio su Linux: creazione dell'icona nel menu delle applicazioni, avvio e chiusura dall'icona.

Il test lavora su una copia di StatLab in una cartella con uno spazio nel nome e con una cartella home
temporanea; al posto dell'installazione usa l'ambiente Python che sta eseguendo i test."""
import configparser
import os
import shlex
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ["Avvia StatLab (Linux).sh", "Crea icona StatLab (Linux).sh", "linux/statlab-app.sh",
           "Avvia StatLab (Mac).command", "Crea app StatLab (Mac).command"]
URL = "http://localhost:8501/_stcore/health"


@pytest.mark.parametrize("script", SCRIPTS)
def test_sintassi_degli_script(script):
    if shutil.which("bash") is None:
        pytest.skip("bash non disponibile")
    r = subprocess.run(["bash", "-n", str(ROOT / script)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def _attivo():
    try:
        urllib.request.urlopen(URL, timeout=2)
        return True
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="solo su Linux")
def test_icona_avvio_e_chiusura(tmp_path):
    if _attivo():
        pytest.skip("la porta 8501 è già occupata da un altro StatLab")
    cartella = tmp_path / "Stat Lab prova"
    shutil.copytree(ROOT, cartella, ignore=shutil.ignore_patterns(".venv", "autosalvataggi", "__pycache__",
                                                                   "preferenze.json", ".git", ".pytest_cache"))
    (cartella / ".venv" / "bin").mkdir(parents=True)
    (cartella / ".venv" / "bin" / "python").symlink_to(sys.executable)
    (cartella / ".venv" / "installato.txt").write_text("ok\n")
    home = tmp_path / "home"
    home.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith("XDG_")}
    env.update(HOME=str(home), PATH=os.environ.get("PATH", ""))

    r = subprocess.run(["bash", str(cartella / "Crea icona StatLab (Linux).sh")], env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    desktop = home / ".local/share/applications/statlab.desktop"
    icona = home / ".local/share/icons/statlab.png"
    assert desktop.is_file() and icona.is_file()
    assert icona.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    cp.read(desktop, encoding="utf-8")
    voce = cp["Desktop Entry"]
    assert voce["Type"] == "Application" and voce["Name"] == "StatLab" and voce["Terminal"] == "false"
    assert voce["Icon"] == str(icona)
    avvio = shlex.split(voce["Exec"])
    chiusura = shlex.split(cp["Desktop Action stop"]["Exec"])
    assert avvio == [str(cartella / "linux" / "statlab-app.sh")]
    assert chiusura == avvio + ["stop"]

    try:
        r = subprocess.run(avvio, env=env, capture_output=True, text=True, timeout=90)
        assert r.returncode == 0, r.stdout + r.stderr
        assert _attivo()
        r = subprocess.run(avvio, env=env, capture_output=True, text=True, timeout=30)   # già avviato
        assert r.returncode == 0
    finally:
        r = subprocess.run(chiusura, env=env, capture_output=True, text=True, timeout=30)
    for _ in range(20):
        if not _attivo():
            break
        time.sleep(0.5)
    assert not _attivo()
