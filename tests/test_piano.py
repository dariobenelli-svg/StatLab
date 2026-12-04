"""Piano di analisi: impronta dei dati, differenze tra versioni, file Excel e risultati nascosti finché il piano
non è accettato."""
import io
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import plan  # noqa: E402

DATI = pd.DataFrame({"Controllo": ["1,2", "1,4", "1,1"], "Trattato": ["2,0", "2,3", "1,9"]}, dtype="string")


def _piano(df=DATI, design="Gruppi indipendenti"):
    return plan.make("🔢 Colonne", [("col_design", "Disegno sperimentale", design),
                                    ("col_sel", "Gruppi da analizzare", ["Controllo", "Trattato"])],
                     df, "Western blot, 3 esperimenti", [["Quanti fattori?", "Uno"]])


def test_impronta_cambia_con_una_cella():
    altro = DATI.copy()
    altro.loc[1, "Trattato"] = "2,4"
    assert plan.fingerprint(DATI) == plan.fingerprint(DATI.copy())
    assert plan.fingerprint(DATI) != plan.fingerprint(altro)
    assert len(plan.fingerprint(DATI)) == 64


def test_differenze_tra_versioni():
    a = plan.accept(_piano())
    assert a["accepted"] and plan.differences(a, _piano()) == []
    altro = DATI.copy()
    altro.loc[0, "Controllo"] = "9"
    diffs = plan.differences(a, _piano(altro, "Dati appaiati o misure ripetute"))
    assert any("dati sono cambiati" in d for d in diffs)
    assert "Disegno sperimentale: Gruppi indipendenti → Dati appaiati o misure ripetute" in diffs


def test_file_excel_del_piano():
    v1 = plan.accept(_piano())
    v2 = plan.accept(_piano(design="Dati appaiati o misure ripetute"))
    raw = plan.to_excel(_piano(), DATI, [v1, v2])
    xl = pd.ExcelFile(io.BytesIO(raw))
    assert xl.sheet_names == ["Piano", "Dati", "Versioni", "Note"]
    piano = pd.read_excel(xl, "Piano", dtype=str).fillna("")
    voci = dict(zip(piano.Voce, piano.Valore))
    assert voci["Disegno sperimentale"] == "Gruppi indipendenti"
    assert voci["Gruppi da analizzare"] == "Controllo; Trattato"
    assert voci["Impronta dei dati (SHA-256)"] == plan.fingerprint(DATI)
    assert voci["Quanti fattori?"] == "Uno"
    versioni = pd.read_excel(xl, "Versioni")
    assert len(versioni) == 2 and "Disegno sperimentale" in versioni.iloc[1, 3]
    dati = pd.read_excel(xl, "Dati", dtype=str)                 # confronto sui valori: con pandas 3 i tipi
    assert list(dati.columns) == list(DATI.columns)             # delle colonne di testo sono diversi
    assert dati.to_numpy().tolist() == DATI.astype(str).to_numpy().tolist()
    assert plan.load_history(plan.dump_history([v1, v2])) == [v1, v2]
    assert plan.load_history("non json") == []


def _app_raggruppate():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "it"
    at.session_state["nav"] = "🧩 Raggruppate"
    at.session_state["tw_plan_on"] = True
    at.run()
    at.button(key="tww_b6").click()
    at.run()
    return at


def _nascosti(at):
    return any("Risultati nascosti" in i.value for i in at.info)


def test_risultati_nascosti_fino_all_accettazione():
    at = _app_raggruppate()
    assert not at.exception and not [e.value for e in at.error]
    assert _nascosti(at)
    assert not at.metric                                    # nessun P mostrato
    at.button(key="tw_plan_b1").click()
    at.run()
    assert not at.exception and not _nascosti(at)
    assert at.metric
    assert any("Piano accettato" in s.value for s in at.success)
    assert len(json.loads(at.session_state["tw_plan_ok"])) == 1
    # cambiare il disegno dopo l'accettazione: avviso e nuova versione su richiesta
    at.radio(key="tw_design").set_value(at.radio(key="tw_design").options[2])
    at.run()
    assert any("Disegno sperimentale" in w.value for w in at.warning)
    at.button(key="tw_plan_b2").click()
    at.run()
    assert len(json.loads(at.session_state["tw_plan_ok"])) == 2
    assert not any("non corrispondono più" in w.value for w in at.warning)


def test_senza_piano_nulla_cambia():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "it"
    at.session_state["nav"] = "🔢 Colonne"
    at.run()
    at.button(key="col_b6").click()
    at.run()
    assert not at.exception and not _nascosti(at) and at.metric


def test_piano_in_colonne_e_in_inglese():
    pytest.importorskip("streamlit")
    import i18n
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "en"
    at.session_state["nav"] = "🔢 Colonne"
    at.session_state["col_plan_on"] = True
    at.run()
    at.button(key="col_b6").click()
    at.run()
    i18n.MISSING.clear()
    at.run()
    assert not at.exception and not at.metric
    at.button(key="col_plan_b1").click()
    at.run()
    assert not at.exception and at.metric
    i18n.set_lang("it")


def test_versione_dal_file_citation():
    import project
    cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert f"version: {project.STATLAB_VERSION}" in cff
    assert _piano()["statlab_version"] == project.STATLAB_VERSION
