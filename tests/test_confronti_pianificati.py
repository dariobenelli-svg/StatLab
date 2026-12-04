"""Confronti pianificati e differenza tra due effetti (sezione Raggruppate): stessi risultati dei test di
riferimento di scipy, applicati a mano."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import stats_core as sc  # noqa: E402


def _dati(seed=3, n=9):
    """Disegno a due fattori con misure ripetute su entrambi: ogni esperimento ha tutte le celle (log10)."""
    rng = np.random.default_rng(seed)
    rows = []
    for s in range(n):
        day = rng.normal(0, 0.8)                         # variabilità tra esperimenti, grande
        for a, da in (("Ctrl", 0.0), ("Farmaco", 0.05)):
            for b, db in (("Vuoto", -2.0), ("A", 0.0), ("A+B", 0.2 + (0.05 if a == "Farmaco" else 0))):
                rows.append((a, b, f"E{s}", day + da + db + rng.normal(0, 0.12)))
    return pd.DataFrame(rows, columns=["A", "B", "S", "Y"])


PAIRS = [(("Ctrl", "Vuoto"), ("Ctrl", "A")), (("Ctrl", "A"), ("Ctrl", "A+B")),
         (("Farmaco", "Vuoto"), ("Farmaco", "A")), (("Farmaco", "A"), ("Farmaco", "A+B"))]


def _cella(d, a, b):
    return d[(d.A == a) & (d.B == b)].sort_values("S").Y.to_numpy()


def test_t_appaiato_e_holm_come_scipy():
    d = _dati()
    tab = sc.planned_comparisons(d, PAIRS, "Holm", 10)
    p = [stats.ttest_rel(_cella(d, *c2), _cella(d, *c1)).pvalue for c1, c2 in PAIRS]
    assert np.allclose(tab.P, p)
    order = np.argsort(p)
    holm = np.maximum.accumulate([min(1, (len(p) - k) * p[i]) for k, i in enumerate(order)])
    expected = np.empty(len(p))
    expected[order] = holm
    assert np.allclose(tab["P corretto"], expected)
    diff = _cella(d, "Ctrl", "A+B") - _cella(d, "Ctrl", "A")
    assert tab.Rapporto[1] == pytest.approx(10 ** diff.mean())
    assert set(tab.Test) == {"t appaiato"} and (tab.n == 9).all()
    assert tab["P di controllo (ranghi)"][1] == pytest.approx(stats.wilcoxon(diff).pvalue)


def test_bonferroni_e_nessuna_correzione():
    d = _dati()
    raw = sc.planned_comparisons(d, PAIRS, "Nessuna").P
    assert np.allclose(sc.planned_comparisons(d, PAIRS, "Bonferroni")["P corretto"], np.minimum(1, raw * 4))
    assert np.allclose(sc.planned_comparisons(d, PAIRS, "Nessuna")["P corretto"], raw)


def test_senza_soggetti_welch():
    d = _dati().drop(columns="S")
    tab = sc.planned_comparisons(d, PAIRS[:1], "Holm")
    ref = stats.ttest_ind(_cella(_dati(), "Ctrl", "A"), _cella(_dati(), "Ctrl", "Vuoto"), equal_var=False)
    assert tab.Test[0] == "t di Welch" and tab.P[0] == pytest.approx(ref.pvalue)


def test_differenza_tra_due_effetti_appaiata():
    d = _dati()
    r = sc.effect_difference(d, "A", "A+B", "Ctrl", "Farmaco", 10)
    dd = (_cella(d, "Farmaco", "A+B") - _cella(d, "Farmaco", "A")) - (_cella(d, "Ctrl", "A+B") - _cella(d, "Ctrl", "A"))
    assert r["P"] == pytest.approx(stats.ttest_1samp(dd, 0).pvalue)
    assert r["Rapporto tra gli effetti"] == pytest.approx(10 ** dd.mean())
    assert r["n"] == 9


def test_differenza_tra_due_effetti_indipendente():
    d = _dati().drop(columns="S")
    r = sc.effect_difference(d, "A", "A+B", "Ctrl", "Farmaco")
    c = [_cella(_dati(), a, b) for a, b in (("Farmaco", "A+B"), ("Farmaco", "A"), ("Ctrl", "A+B"), ("Ctrl", "A"))]
    m = c[0].mean() - c[1].mean() - c[2].mean() + c[3].mean()
    assert r["Differenza tra gli effetti"] == pytest.approx(m)
    assert 0 <= r["P"] <= 1


def test_blocco_nell_app():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "it"
    at.session_state["nav"] = "🧩 Raggruppate"
    at.run()
    at.button(key="tww_b6").click()
    at.run()
    at.radio(key="tw_design").set_value(at.radio(key="tw_design").options[2])
    at.run()
    ms = at.multiselect(key="tw_plan")
    ms.set_value(ms.options[:2])
    at.run()
    assert not at.exception and not [e.value for e in at.error]
    assert any("P corretto" in str(df.value.columns.tolist()) for df in at.dataframe)


def test_confronti_discordanti_segnalati():
    rows = [(("Ctrl", "A"), ("Ctrl", "A+B"), 0.68), (("Farmaco", "A"), ("Farmaco", "A+B"), 0.004),
            (("Ctrl", "Vuoto"), ("Ctrl", "A"), 0.001), (("Farmaco", "Vuoto"), ("Farmaco", "A"), 0.001)]
    out = sc.discordant_pairs(rows)
    assert out == [("A", ("A", "A+B"), [("Ctrl", 0.68), ("Farmaco", 0.004)])]
    assert sc.discordant_pairs(rows[2:]) == []                      # entrambi significativi: nessun avviso


def test_rapporti_per_soggetto_e_grafico():
    d = _dati()
    r = sc.ratios_by_subject(d, "A", "A+B", 10)
    diff = _cella(d, "Ctrl", "A+B") - _cella(d, "Ctrl", "A")
    assert np.allclose(np.sort(r["Ctrl"].to_numpy()), np.sort(10 ** diff))
    raw = d.assign(Y=10 ** d.Y)
    r2 = sc.ratios_by_subject(raw, "A", "A+B")             # dati non trasformati: quoziente
    assert np.allclose(np.sort(r2["Ctrl"].to_numpy()), np.sort(10 ** diff))
    import plots as pl
    fig = pl.ratio_plot(r, "A+B / A")
    assert fig.axes[0].get_yscale() == "log"
    with pytest.raises(ValueError):
        sc.ratios_by_subject(d.drop(columns="S"), "A", "A+B", 10)


def test_grafico_dei_rapporti_nell_app():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "it"
    at.session_state["nav"] = "🧩 Raggruppate"
    at.run()
    at.button(key="tww_b6").click()
    at.run()
    at.radio(key="tw_design").set_value(at.radio(key="tw_design").options[2])
    at.run()
    assert not at.exception and not [e.value for e in at.error]
    assert any("in ogni esperimento" in m.value for m in at.markdown)


def test_intervalli_corretti_coerenti_con_i_p():
    d = _dati()
    m = len(PAIRS)
    bon = sc.planned_comparisons(d, PAIRS, "Bonferroni")
    raw = sc.planned_comparisons(d, PAIRS, "Nessuna")
    for i, (c1, c2) in enumerate(PAIRS):
        diff = _cella(d, *c2) - _cella(d, *c1)
        se = diff.std(ddof=1) / np.sqrt(len(diff))
        q = stats.t.ppf(1 - 0.05 / (2 * m), len(diff) - 1)
        assert bon["IC corretto (basso)"][i] == pytest.approx(diff.mean() - q * se)
        assert bon["IC corretto (alto)"][i] == pytest.approx(diff.mean() + q * se)
    # senza correzione l'intervallo corretto coincide con quello al 95%
    assert np.allclose(raw["IC corretto (basso)"], raw["IC 95% (basso)"])
    # un intervallo corretto esclude lo zero se e solo se il P corretto è sotto 0.05
    for tab in (bon, sc.planned_comparisons(d, PAIRS, "Holm")):
        esclude = (tab["IC corretto (basso)"] > 0) | (tab["IC corretto (alto)"] < 0)
        assert (esclude == (tab["P corretto"] < 0.05)).all()
    # Holm: il confronto con il P più grande usa la soglia non corretta
    holm = sc.planned_comparisons(d, PAIRS, "Holm")
    k = int(holm.P.idxmax())
    assert holm["IC corretto (basso)"][k] == pytest.approx(holm["IC 95% (basso)"][k])


def test_grafico_a_foresta():
    import plots as pl
    rows = [{"label": "A", "est": 2.0, "lo": 1.2, "hi": 3.5, "p": 0.01},
            {"label": "B", "est": 1.1, "lo": 0.8, "hi": 1.6, "p": 0.4, "sep": True}]
    fig = pl.forest_plot(rows, log=True, xlabel="Rapporto")
    ax = fig.axes[0]
    assert ax.get_xscale() == "log"
    assert {t.get_text() for t in ax.get_yticklabels()} >= {"A", "B"}
    fig2 = pl.forest_plot([{"label": "x", "est": -0.3, "lo": -0.5, "hi": -0.1, "p": 0.002}], log=False)
    assert fig2.axes[0].get_xscale() == "linear"


def test_grafico_a_foresta_nell_app():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "it"
    at.session_state["nav"] = "🧩 Raggruppate"
    at.run()
    at.button(key="tww_b6").click()
    at.run()
    at.radio(key="tw_design").set_value(at.radio(key="tw_design").options[2])
    at.run()
    ms = at.multiselect(key="tw_plan")
    ms.set_value(ms.options[:3])
    at.run()
    assert not at.exception and not [e.value for e in at.error]
    assert any("Grafico a foresta" in m.value for m in at.markdown)
    at.radio(key="tw_fp_ci").set_value("Al 95% per ciascun confronto")
    at.checkbox(key="tw_fp_ed").check()
    at.run()
    assert not at.exception and not [e.value for e in at.error]
