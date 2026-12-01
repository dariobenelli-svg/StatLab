"""Impostazioni comuni dei test.

I test controllano i testi in italiano: dopo ogni test la lingua torna all'italiano, anche se un test ha
avviato l'app (che all'avvio sceglie l'inglese).

I test non devono toccare i file dell'utente: i salvataggi automatici e le preferenze vengono
reindirizzati in una cartella temporanea, altrimenti i test che avviano l'app potrebbero
sostituire le sessioni recenti salvate in `autosalvataggi`."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(autouse=True)
def _file_utente_protetti(tmp_path, monkeypatch):
    import i18n
    import project
    monkeypatch.setattr(project, "AUTOSAVE_DIR", tmp_path / "autosalvataggi")
    monkeypatch.setattr(i18n, "PREF", tmp_path / "preferenze.json")
    yield


@pytest.fixture(autouse=True)
def _lingua_italiana():
    import i18n
    i18n.set_lang("it")
    yield
    i18n.set_lang("it")
