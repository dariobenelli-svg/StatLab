"""Dati scritti o incollati dall'utente: ogni cella che non è un numero va segnalata, mai scartata in silenzio.

Prima di questi controlli una cella come «n.d.» o «<0,1» spariva senza avvisi e il test veniva calcolato
sui valori rimasti; incollando «12,5» in una cella numerica della griglia si otteneva 125.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import stats_core as sc  # noqa: E402


def _parse(cells):
    vals, issues = sc.parse_numbers(pd.Series(cells, dtype="string"))
    return list(vals), {(p.row, p.kind) for p in issues}


@pytest.mark.parametrize("text, value", [
    ("12,5", 12.5), ("12.5", 12.5), (" 7 ", 7.0), ("-3,5", -3.5), ("−3,5", -3.5), ("+2", 2.0),
    (",5", 0.5), ("1e-3", 0.001), ("2,5E3", 2500.0),
    ("1.234,5", 1234.5), ("1,234.5", 1234.5), ("1.234.567", 1234567.0), ("1,234,567", 1234567.0),
    ("1 234", 1234.0), ("1 234,5", 1234.5), ("0,234", 0.234),
])
def test_numeri_letti(text, value):
    vals, issues = _parse([text])
    assert vals[0] == pytest.approx(value)
    assert not issues


@pytest.mark.parametrize("text, kind", [
    ("n.d.", "missing"), ("NA", "missing"), ("-", "missing"), ("nan", "missing"),
    ("<0.1", "censored"), ("> 100", "censored"), ("≤5", "censored"),
    ("#DIV/0!", "excel"), ("#VALUE!", "excel"),
    ("12%", "percent"),
    ("12.3.4", "text"), ("12 mg", "text"), ("abc", "text"), ("inf", "text"), ("1,2,3", "text"),
])
def test_celle_non_numeriche_segnalate(text, kind):
    vals, issues = _parse(["5", text])
    assert np.isnan(vals[1])
    assert issues == {(1, kind)}


def test_virgola_ambigua_segnalata_solo_se_le_migliaia_sono_plausibili():
    vals, issues = _parse(["1,234", "2,345"])          # solo valori con tre decimali: decimali
    assert vals == pytest.approx([1.234, 2.345]) and not issues
    vals, issues = _parse(["1.032", "2.031", "0.98"])  # densità ottiche: decimali, nessun avviso
    assert vals == pytest.approx([1.032, 2.031, 0.98]) and not issues
    vals, issues = _parse(["987", "1,234", "2,345"])   # accanto a un intero: forse migliaia
    assert vals == pytest.approx([987, 1.234, 2.345])
    assert issues == {(1, "ambiguous"), (2, "ambiguous")}
    _, issues = _parse(["1,234", "2,5", "987"])        # «2,5» chiarisce: la virgola è decimale
    assert not issues
    _, issues = _parse(["1,234", "0.5"])               # il punto è il decimale: la virgola forse migliaia
    assert issues == {(0, "ambiguous")}


def test_colonne_gia_numeriche_invariate():
    s = pd.Series([1.5, np.nan, 3.0])
    vals, issues = sc.parse_numbers(s)
    assert vals.equals(s) and not issues
    assert sc.to_numeric(pd.Series(["12,5", "n.d."], dtype="string")).iloc[0] == 12.5


def test_quota_numerica():
    assert sc.numeric_share(pd.Series(["1", "2", "n.d.", None, ""], dtype="string")) == (3, pytest.approx(2 / 3))


# ------------------------------------------------------------------ dall'interfaccia

def _app():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "it"
    at.session_state["nav"] = "🔢 Colonne"
    at.run()
    return at


def _incolla(at, testo):
    at.text_area(key="col_paste").set_value(testo)
    at.run()
    at.button(key="col_b2").click()
    at.run()


def test_tabella_modificabile_sempre_di_testo():
    """Le celle della griglia sono testo: «12,5» incollato arriva intatto e viene letto come 12,5."""
    at = _app()
    assert all(str(t) == "string" for t in at.session_state["col_base"].dtypes)
    at.button(key="col_b6").click()            # anche l'esempio
    at.run()
    assert all(str(t) == "string" for t in at.session_state["col_base"].dtypes)


def test_celle_non_numeriche_segnalate_nell_app():
    at = _app()
    _incolla(at, "A\tB\n12,5\t3\nn.d.\t4\n<0,1\t5\n10\t6\n11\t7\n9\tabc\n")
    assert not at.exception
    avvisi = [w.value for w in at.warning]
    info = [i.value for i in at.info]
    assert any("«A»" in w and "riga 3 «<0,1»" in w for w in avvisi)          # censurato
    assert any("«B»" in w and "riga 6 «abc»" in w for w in avvisi)           # testo
    assert any("«A»" in i and "riga 2 «n.d.»" in i for i in info)            # mancante dichiarato
    assert any(w.startswith("Ci sono avvisi sui dati inseriti") for w in avvisi)   # anche sopra i risultati
    assert at.session_state["col_base"]["A"].tolist()[0] == "12,5"            # il dato resta come scritto


def test_dati_puliti_senza_avvisi():
    at = _app()
    _incolla(at, "A\tB\n12,5\t3\n10,1\t4\n11\t5\n9,8\t6\n")
    assert not at.exception
    assert not [w.value for w in at.warning if "Colonna" in w.value or "avvisi sui dati" in w.value]


def test_virgola_ambigua_nell_app():
    at = _app()
    _incolla(at, "A\tB\n987\t3\n1,234\t4\n2,345\t5\n")
    assert any("«A»" in w.value and "1234" in w.value for w in at.warning)
