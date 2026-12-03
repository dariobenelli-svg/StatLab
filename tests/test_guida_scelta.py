"""Finestra guidata «Scegli l'analisi»: ogni percorso di risposte porta a un consiglio valido, e i casi di
laboratorio tipici portano all'analisi attesa."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import guided  # noqa: E402
import i18n  # noqa: E402
import stats_core as sc  # noqa: E402

APP = (ROOT / "app.py").read_text(encoding="utf-8")
SECTIONS = re.findall(r'^    "([^"]+)": section_\w+,$', APP, re.M)
TW_DESIGNS = re.findall(r'"(Tutte le misure indipendenti|Misure ripetute su [^"]+)"', APP)
OPTIONS = {
    "col_design": ["Gruppi indipendenti", "Dati appaiati o misure ripetute", "Confronto con un valore teorico"],
    "col_gauss": ["Gaussiana (test parametrico)", "Non gaussiana (test non parametrico)"],
    "col_var": ["Uguali", "Diverse (correzione di Welch)"],
    "col_nmode": sc.NORM_MODES, "tw_nmode": sc.NORM_MODES, "tw_design": TW_DESIGNS,
    "xy_model": list(sc.MODELS),
    "xy_xlog": ["Concentrazioni (le trasformo io in log₁₀)", "Già in scala log₁₀"],
}


@pytest.fixture(autouse=True)
def _lingua():
    yield
    i18n.set_lang("it")


def _paths(answers=None):
    """Tutti i percorsi completi di risposte."""
    answers = answers or {}
    nxt = [q for q in guided.visible(answers) if q.key not in answers]
    if not nxt:
        yield dict(answers)
        return
    for value, _ in nxt[0].options:
        yield from _paths({**answers, nxt[0].key: value})


def _posthoc_ok(key, value):
    m = re.fullmatch(r"col_ph_(True|False)_(True|False)_(True|False)", key)
    assert m, key
    paired, param = m.group(1) == "True", m.group(2) == "True"
    if paired:
        opts = sc.POSTHOC_RM if param else ["Dunn (tutti contro tutti)", "Dunn (ognuno contro il controllo)", "Nessuno"]
    else:
        opts = sc.POSTHOC_ORD if param else sc.POSTHOC_KW
    assert value in opts, (key, value)


@pytest.mark.parametrize("lang", ["it", "en"])
def test_ogni_percorso_porta_a_un_consiglio_valido(lang):
    i18n.set_lang(lang)
    paths = list(_paths())
    assert len(paths) > 100
    for a in paths:
        adv = guided.advise(a)
        assert adv.title and (adv.why or adv.cautions), a
        assert adv.nav is None or adv.nav in SECTIONS, (a, adv.nav)
        for k, v in adv.settings.items():
            if k.startswith("col_ph_"):
                _posthoc_ok(k, v)
            else:
                assert v in OPTIONS[k], (a, k, v)
        for text in adv.why + adv.cautions + adv.steps + [w for _, w in adv.alternatives]:
            assert text.strip() and " — " not in text, text


def test_ogni_domanda_ha_testi_nelle_due_lingue():
    for q in guided.QUESTIONS:
        assert all(q.text) and all(q.help), q.key
        for _, lab in q.options:
            assert len(lab) == 2 and all(lab), q.key


def test_rapporti_due_fattori_ripetuti():
    a = dict(goal="compare", factors="two", unit="sample", paired="yes", values="ratio", replicates="both", n="3")
    adv = guided.advise(a)
    assert adv.nav == "🧩 Raggruppate"
    assert adv.settings["tw_design"].startswith("Misure ripetute su entrambi")
    assert adv.settings["tw_nmode"] == "log10 dei valori"
    assert any("media dei pozzetti" in c for c in adv.cautions)


def test_stabilita_proteica_con_cicloesimide():
    a = dict(goal="curve", param="halflife", curves="several", replicates="bio", n="3")
    adv = guided.advise(a)
    assert adv.nav == "📉 XY e curve" and adv.settings["xy_model"] == "Decadimento esponenziale a una fase"
    assert any("plateau" in c for c in adv.cautions)


def test_western_blot_contro_il_controllo():
    a = dict(goal="compare", factors="one", levels="many", unit="sample", paired="yes", compare_to="control",
             values="ratio", replicates="bio", n="3")
    adv = guided.advise(a)
    assert adv.nav == "🔢 Colonne"
    assert adv.settings["col_design"] == "Dati appaiati o misure ripetute"
    assert adv.settings["col_nmode"] == "log10 dei valori"
    assert adv.settings["col_ph_True_True_False"] == "Dunnett (ognuno contro il controllo)"


def test_due_gruppi_indipendenti_welch():
    a = dict(goal="compare", factors="one", levels="two", unit="sample", paired="no", values="symmetric",
             replicates="bio", n="6")
    adv = guided.advise(a)
    assert adv.settings["col_var"] == "Diverse (correzione di Welch)" and "col_nmode" not in adv.settings


def test_punteggi_ordinali_test_sui_ranghi():
    a = dict(goal="compare", factors="one", levels="many", unit="sample", paired="no", compare_to="all",
             values="ordinal", replicates="bio", n="6")
    adv = guided.advise(a)
    assert adv.title.startswith("Kruskal-Wallis")
    assert adv.settings["col_ph_False_False_False"] == "Dunn (tutti contro tutti)"


def test_cellule_annidate_superplot():
    adv = guided.advise(dict(goal="compare", factors="one", levels="two", unit="cells", paired="no",
                             values="symmetric", replicates="both", n="3"))
    assert adv.nav == "🧫 SuperPlot"


def test_fuori_perimetro_e_mancanti_senza_sezione():
    assert guided.advise(dict(goal="compare", factors="more")).nav is None
    assert guided.advise(dict(goal="counts")).nav is None


def test_repliche_tecniche_e_n_piccolo_avvisati():
    a = dict(goal="compare", factors="one", levels="two", unit="sample", paired="no", values="symmetric",
             replicates="tech")
    assert any("repliche tecniche" in c for c in guided.advise(a).cautions)
    a.update(replicates="bio", n="2")
    assert any("due repliche" in c for c in guided.advise(a).cautions)


def test_finestra_nell_app():
    """Dall'avvio: si risponde alle domande, si preme il pulsante e si apre la sezione con le impostazioni."""
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "it"
    at.run()
    assert at.session_state["nav"] == "🧭 Scegli l'analisi"
    for key, value in [("goal", "compare"), ("factors", "one"), ("levels", "many"), ("unit", "sample"),
                       ("paired", "yes"), ("compare_to", "control"), ("values", "ratio"), ("replicates", "bio"),
                       ("n", "3")]:
        at.radio(key=f"wz_{key}").set_value(value)
        at.run()
        assert not at.exception
    assert any("Dunnett" in m.value for m in at.markdown)
    at.button(key="wz_apply_b1").click()
    at.run()
    assert not at.exception
    assert at.session_state["nav"] == "🔢 Colonne"
    assert at.session_state["col_design"] == "Dati appaiati o misure ripetute"
    assert at.session_state["col_nmode"] == "log10 dei valori"
    at.button(key="col_b6").click()           # con i dati dell'esempio l'analisi parte con quelle scelte
    at.run()
    assert not at.exception
    assert any("misure ripetute" in m.value for m in at.markdown if "statlab-test" in m.value)
