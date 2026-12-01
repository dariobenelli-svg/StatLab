"""Confronto con i risultati di GraphPad Prism sugli esercizi del corso Babraham
(GraphPad course datasets). I dati sono riportati qui per intero; i valori attesi
sono quelli calcolati da Prism nel materiale del corso."""
import numpy as np
import pandas as pd
import pytest

import stats_core as sc


def _p(table, label):
    v = table.set_index("Parametro").loc[label, "Valore"]
    return float(str(v).split()[0])


def test_mann_whitney_valori_pari_p_esatta():
    camb = [3, 4, 2, 4, 5, 1, 3, 2]
    oxf = [6, 5, 7, 6, 4, 7, 4, 5]
    r = sc.mann_whitney("Cambridge", np.array(camb, float), "Oxford", np.array(oxf, float))
    assert r.p == pytest.approx(0.00373, abs=5e-5)          # Prism: 0.0037
    tab = r.table.set_index("Parametro")["Valore"]
    assert tab["Calcolo di P"] == "esatto"
    assert float(tab["U di Mann-Whitney"]) == 5


def test_mann_whitney_senza_pari_coincide_con_scipy():
    from scipy import stats
    rng = np.random.default_rng(3)
    a, b = rng.normal(size=7), rng.normal(size=9)
    r = sc.mann_whitney("a", a, "b", b)
    assert r.p == pytest.approx(stats.mannwhitneyu(a, b, method="exact").pvalue, rel=1e-9)


def test_spearman_p_esatta():
    dom = [1, 2, 3, 4, 5, 6]
    eggs = [5777, 4225, 2674, 1249, 749, 870]
    r = sc.correlation(dom, eggs)
    assert _p(r.table, "P (Spearman, due code)") == pytest.approx(0.0167, abs=1e-4)   # Prism: 0.017
    assert r.table.set_index("Parametro").loc["Calcolo di P (Spearman)", "Valore"] == "esatto"


def test_spearman_campione_grande_usa_approssimazione():
    rng = np.random.default_rng(4)
    r = sc.correlation(rng.normal(size=20), rng.normal(size=20))
    assert r.table.set_index("Parametro").loc["Calcolo di P (Spearman)", "Valore"] == "approssimazione t"


VIOLIN = pd.DataFrame({
    "A": [9, 9.5, 5, 7.5, 9.5, 7.5, 8, 7, 8.5, 6],
    "B": [7, 6.5, 7, 7.5, 5, 8, 6, 6.5, 7, 7],
    "C": [6, 8, 4, 6, 7, 6.5, 6, 4, 6.5, 3],
})


def test_friedman_p_esatta_e_dunn():
    r = sc.friedman(VIOLIN)
    assert r.p == pytest.approx(0.00326, abs=5e-5)          # Prism: 0.0033
    assert r.table.set_index("Parametro").loc["Calcolo di P", "Valore"] == "esatto"
    ph = r.posthoc.set_index("Confronto")
    assert ph.loc["A vs C", "P corretto"] == pytest.approx(0.0052, abs=1e-4)   # Prism: 0.0052


def test_friedman_esatto_coincide_con_enumerazione_diretta():
    import itertools
    from scipy import stats
    Y = np.array([[1, 2, 2], [3, 1, 2], [2, 3, 1], [1, 3, 2]], float)
    R = np.apply_along_axis(stats.rankdata, 1, Y)
    obs = (R.sum(0) ** 2).sum()
    hits = tot = 0
    for combo in itertools.product(*[list(itertools.permutations(row)) for row in R]):
        tot += 1
        hits += (np.array(combo).sum(0) ** 2).sum() >= obs - 1e-9
    assert sc._friedman_exact_p(Y) == pytest.approx(hits / tot, rel=1e-12)


def test_friedman_tabella_grande_torna_all_approssimazione():
    rng = np.random.default_rng(5)
    r = sc.friedman(pd.DataFrame(rng.normal(size=(12, 6))))
    assert r.table.set_index("Parametro").loc["Calcolo di P", "Valore"] == "approssimazione χ²"


def test_anova_rm_dunnett_appaiato_neutrophils():
    m = pd.DataFrame({
        "WT": [34, 23, 45, 54, 85], "KO": [53, 52, 69, 77, 99],
        "KO+T1": [35, 30, 39, 38, 45], "KO+T2": [91, 99, 78, 90, 135],
    })
    r = sc.anova_rm(m, posthoc="Dunnett (ognuno contro il controllo)")
    ph = r.posthoc.set_index("Confronto")
    got = {c: float(v) for c, v in ph["P corretto"].items()}
    exp = {"KO": 0.0023, "KO+T1": 0.4941, "KO+T2": 0.0067}            # Prism
    for g, pv in exp.items():
        key = next(c for c in got if g in c.split(" vs ") and "WT" in c)
        assert got[key] == pytest.approx(pv, abs=2e-4), key
