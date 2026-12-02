"""La guida: struttura dei capitoli, blocchi di dati da copiare e numeri citati negli esempi.

I numeri riportati nella guida vengono ricalcolati qui: se una modifica al codice li cambiasse,
il test fallirebbe e ricorderebbe di aggiornare il testo."""
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import stats_core as sc

ROOT = Path(__file__).resolve().parents[1]
GUIDA = ROOT / "guida"
LINGUE = sorted(p.name for p in GUIDA.iterdir() if p.is_dir())


def _capitoli(lingua):
    return sorted((GUIDA / lingua).glob("*.md"))


def _blocchi(testo):
    return re.findall(r"```text\n(.*?)```", testo, flags=re.S)


def test_ci_sono_i_capitoli():
    assert "it" in LINGUE
    assert len(_capitoli("it")) >= 10


@pytest.mark.parametrize("lingua", LINGUE)
def test_stessi_capitoli_in_ogni_lingua(lingua):
    num = lambda files: [f.name.split("_", 1)[0] for f in files]  # noqa: E731
    assert num(_capitoli(lingua)) == num(_capitoli("it"))


@pytest.mark.parametrize("lingua", LINGUE)
def test_formato_dei_capitoli(lingua):
    for f in _capitoli(lingua):
        testo = f.read_text(encoding="utf-8")
        assert testo.startswith("# "), f.name
        assert "$" not in testo, f"{f.name}: il simbolo $ verrebbe letto come formula"
        assert testo.count("```") % 2 == 0, f"{f.name}: blocco di codice non chiuso"


@pytest.mark.parametrize("lingua", LINGUE)
def test_i_blocchi_di_dati_si_incollano(lingua):
    """I blocchi con più colonne devono essere separati da tabulazioni, come quando si copia da Excel."""
    for f in _capitoli(lingua):
        for b in _blocchi(f.read_text(encoding="utf-8")):
            righe = b.strip("\n").splitlines()
            if len(righe) < 2 or len(righe[0].split()) < 2:
                continue        # una sola colonna (per esempio i valori da interpolare)
            assert "\t" in righe[0], f"{f.name}: blocco senza tabulazioni"
            df = pd.read_csv(io.StringIO(b), sep="\t")
            assert df.shape[1] >= 2 and df.shape[0] >= 2
            assert all(pd.api.types.is_numeric_dtype(df[c]) for c in df.columns[1:]), f.name


def test_la_guida_si_apre_in_ogni_capitolo():
    from streamlit.testing.v1 import AppTest
    for lingua in LINGUE:
        for num in [f.name.split("_", 1)[0] for f in _capitoli(lingua)]:
            at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
            at.session_state["proj_lang"] = lingua
            at.session_state["nav"] = "❓ Guida"
            at.session_state["help_ch"] = num
            at.run()
            assert not at.exception, (lingua, num, at.exception)
            assert any(m.value.startswith("## ") for m in at.markdown), (lingua, num)


# ------------------------------------------------------------------ i numeri citati negli esempi

def test_numeri_esempio_due_gruppi():
    c = np.array([12.1, 10.8, 13.5, 11.2, 12.9, 11.7])
    t = np.array([15.3, 14.1, 16.8, 13.9, 15.7, 16.2])
    r = sc.ttest_unpaired("Controllo", c, "Trattato", t, False)
    assert sc.fmt_p(r.p) == "0.0004"
    tab = r.table.set_index("Parametro").Valore
    assert tab["Differenza (Trattato − Controllo)"] == "3.300"
    assert tab["IC 95% della differenza"] == "1.900 ; 4.700"


def test_numeri_esempio_appaiato():
    df = pd.DataFrame({"Controllo": [100, 85, 120, 95], "Trattato": [130, 108, 150, 118]}, dtype=float)
    assert sc.fmt_p(sc.ttest_paired(sc.paired_matrix(df, ["Controllo", "Trattato"])).p) == "0.0010"
    assert sc.fmt_p(sc.ttest_unpaired("Controllo", df.Controllo.values, "Trattato", df.Trattato.values,
                                      False).p) == "0.0633"
    dn = sc.normalize_columns(df, "Percentuale del controllo", "Controllo", True)
    r = sc.one_sample_tests({"Trattato": dn.Trattato.to_numpy(float)}, 100, True)
    assert round(float(r.vs_value.P.iloc[0]), 4) == 0.0003


def test_numeri_esempio_anova_tukey_dunnett():
    g = {"Controllo": [1.02, 0.95, 1.10, 0.88, 1.05, 0.97], "Trattamento A": [1.45, 1.62, 1.38, 1.55, 1.71],
         "Trattamento B": [2.10, 1.95, 2.32, 2.05, 2.40, 2.18], "Trattamento C": [1.20, 1.08, 1.31, 1.15, 1.02, 1.25]}
    g = {k: np.array(v) for k, v in g.items()}
    p_of = lambda r: dict(zip(r.posthoc.Confronto, r.posthoc["P corretto"]))  # noqa: E731
    tukey = p_of(sc.anova_oneway(g, "Tukey (tutti contro tutti)", None))
    dunnett = p_of(sc.anova_oneway(g, "Dunnett (ognuno contro il controllo)", "Controllo"))
    assert round(tukey["Controllo vs Trattamento C"], 3) == 0.114
    assert round(dunnett["Controllo vs Trattamento C"], 3) == 0.070


def test_numeri_esempio_retta_di_taratura():
    x = np.repeat([0, 125, 250, 500, 750, 1000.], 2)
    y = np.array([0.002, 0.004, 0.118, 0.124, 0.231, 0.239, 0.452, 0.461, 0.668, 0.659, 0.881, 0.893])
    f = sc.fit_curve(x, y, "Retta (regressione lineare)")
    xs = f.interpolate(np.array([0.350, 0.512, 0.950]))
    assert [round(float(v), 1) for v in xs[:2]] == [387.0, 571.5]
    assert round(float(xs[2])) == 1070


def test_navigazione_tra_i_capitoli_con_i_pulsanti():
    """Avanti e indietro più volte, poi in un'altra sezione e di nuovo nella guida: nessun errore."""
    from streamlit.testing.v1 import AppTest
    for lingua in LINGUE:
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
        at.session_state["proj_lang"] = lingua
        at.session_state["nav"] = "❓ Guida"
        at.run()
        visti = [at.session_state["help_ch"]]
        for _ in range(len(_capitoli(lingua)) - 1):
            [b for b in at.button if b.key == "help_b2"][0].click().run()
            assert not at.exception, at.exception
            visti.append(at.session_state["help_ch"])
        assert visti == [f.name.split("_", 1)[0] for f in _capitoli(lingua)]
        for _ in range(3):
            [b for b in at.button if b.key == "help_b1"][0].click().run()
            assert not at.exception, at.exception
        at.session_state["nav"] = "🔢 Colonne"
        at.run()
        assert not at.exception, at.exception
        at.session_state["nav"] = "❓ Guida"
        at.run()
        assert not at.exception, at.exception
        assert at.session_state["help_ch"] == visti[-4]
