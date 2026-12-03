"""Traduzioni: cataloghi coerenti, risultati numerici identici in ogni lingua, progetti indipendenti dalla
lingua con cui sono stati salvati."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import i18n  # noqa: E402
import interpret as ip  # noqa: E402
import stats_core as sc  # noqa: E402

LANGS = [c for c in i18n.LANGS if c != "it" and (i18n.DIR / f"{c}.json").exists()]
FIELDS = re.compile(r"\{(\w+)[^{}]*\}")


@pytest.fixture(autouse=True)
def _italiano_alla_fine():
    yield
    i18n.set_lang("it")


@pytest.mark.parametrize("code", LANGS)
def test_catalogo_segnaposti(code):
    cat = json.loads((i18n.DIR / f"{code}.json").read_text(encoding="utf-8"))
    assert len(cat) > 600
    for it, tr in cat.items():
        assert sorted(FIELDS.findall(it)) == sorted(FIELDS.findall(tr)), (it, tr)
        assert tr.strip(), it


def _analisi():
    rng = np.random.default_rng(5)
    g = {"Controllo": rng.normal(10, 1, 6), "A": rng.normal(12, 1, 6), "B": rng.normal(10.5, 1, 6)}
    out = [sc.anova_oneway(g, "Tukey (tutti contro tutti)"), sc.kruskal(g, "Dunn (tutti contro tutti)"),
           sc.ttest_unpaired("Controllo", g["Controllo"], "A", g["A"]),
           sc.mann_whitney("Controllo", g["Controllo"], "A", g["A"])]
    lines = ip.columns(out[0], g)
    return out, lines


@pytest.mark.parametrize("code", LANGS)
def test_numeri_identici_e_frasi_complete(code):
    i18n.set_lang("it")
    ref, _ = _analisi()
    i18n.set_lang(code)
    i18n.MISSING.clear()
    res, lines = _analisi()
    for a, b in zip(ref, res):
        assert a.p == b.p
        if a.posthoc is not None:
            na, nb = a.posthoc.select_dtypes("number"), b.posthoc.select_dtypes("number")
            assert np.allclose(na.to_numpy(float), nb.to_numpy(float), equal_nan=True)
        assert "{" not in b.conclusion
        shown = i18n.tdf(b.table)
        num = b.table.select_dtypes("number")
        assert np.allclose(num.to_numpy(float), shown[[i18n.tx(c) for c in num.columns]].to_numpy(float),
                           equal_nan=True)
    for ln in lines:
        assert "{" not in ln and "}" not in ln
    assert not i18n.MISSING, sorted(i18n.MISSING)[:10]


@pytest.mark.parametrize("code", LANGS)
def test_etichette_con_nomi(code):
    i18n.set_lang(code)
    cat = i18n.catalog(code)
    if "Media {n}" in cat:
        assert i18n.tx("Media Controllo") == cat["Media {n}"].format(n=cat.get("Controllo", "Controllo"))
    assert i18n.tx("Gruppo qualunque") == "Gruppo qualunque"        # i dati dell'utente restano com'erano


def test_progetto_indipendente_dalla_lingua():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    import project
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "en" if "en" in LANGS else "it"
    at.session_state["nav"] = "🔢 Colonne"
    at.run()
    assert not at.exception
    at.button(key="col_b6").click()          # all'avvio la tabella è vuota: si carica l'esempio
    at.run()
    kind = [w for w in at.selectbox if w.key == "col_kind"]
    assert kind
    if kind:
        kind[0].set_value("Violino").run()
    obj = project.build(at.session_state, "prova")
    settings = obj.get("settings", obj.get("impostazioni", {}))
    flat = json.dumps(settings, ensure_ascii=False)
    assert "proj_lang" not in flat                      # la lingua non viene salvata nel progetto
    if kind:
        assert "Violino" in flat and "Violin\"" not in flat   # valori interni, non le etichette tradotte


@pytest.mark.parametrize("code", LANGS)
@pytest.mark.parametrize("dtype", [object, "string", "category"])
def test_tabelle_tradotte_con_ogni_tipo_di_testo(code, dtype):
    """Le celle di testo vanno tradotte qualunque sia il loro tipo in pandas (anche il tipo «str» di pandas 3)."""
    i18n.set_lang(code)
    df = pd.DataFrame({"Parametro": ["H di Kruskal-Wallis", "Rango medio A"], "Valore": ["54.69", "52.17"]})
    df["Parametro"] = df["Parametro"].astype(dtype)
    if int(pd.__version__.split(".")[0]) >= 3:      # in pandas 3 il tipo «str» è già il predefinito
        df2 = pd.DataFrame({"Parametro": ["H di Kruskal-Wallis", "Rango medio A"]})
    else:                                            # in pandas 2 va attivato con l'opzione apposita
        with pd.option_context("future.infer_string", True):
            df2 = pd.DataFrame({"Parametro": ["H di Kruskal-Wallis", "Rango medio A"]})
    for d in (df, df2):
        shown = i18n.tdf(d)
        cat = i18n.catalog(code)
        assert shown.iloc[0, 0] == cat["H di Kruskal-Wallis"]
        assert shown.iloc[1, 0] == cat["Rango medio {n}"].format(n="A")
