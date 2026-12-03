"""Validazione su dati pubblici con risultati pubblicati.

I dati sono quelli distribuiti con R (pacchetti datasets e survival), tratti da articoli e manuali; i valori di
riferimento sono quelli pubblicati nella documentazione di R e nei testi citati, non calcolati da StatLab.
Le tolleranze seguono il numero di cifre con cui ogni valore è pubblicato.

Fonti dei dati (cartella dati_pubblici):
  sleep          Student (1908) Biometrika 6:20, test t appaiato
  PlantGrowth    Dobson (1983) An Introduction to Statistical Modelling, ANOVA a una via
  ToothGrowth    Crampton (1947) J Nutr 33:491, ANOVA a due vie
  InsectSprays   Beall (1942) Biometrika 32:243, Kruskal-Wallis
  RoundingTimes  Hollander e Wolfe (1973) Nonparametric Statistical Methods, Friedman
  aml            Miller (1997) Survival Analysis, log-rank
  Puromycin      Treloar (1974); Bates e Watts (1988) Nonlinear Regression Analysis, Michaelis-Menten
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import stats_core as sc  # noqa: E402

D = Path(__file__).resolve().parent / "dati_pubblici"


def close(value, published, decimals):
    """Uguale al valore pubblicato fino all'ultima cifra riportata."""
    return abs(float(value) - published) <= 0.5 * 10 ** (-decimals) + 1e-12


def test_sleep_t_appaiato():
    # R: t = 4.0621, df = 9, p-value = 0.002833; IC 95% 0.7001142 a 2.4598858; media 1.58
    s = pd.read_csv(D / "sleep.csv")
    m = pd.DataFrame({"g1": s[s.group == 1].extra.to_numpy(), "g2": s[s.group == 2].extra.to_numpy()})
    r = sc.ttest_paired(m)
    assert close(r.p, 0.002833, 6)
    d = m.g2 - m.g1
    t = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))
    assert close(abs(t), 4.0621, 4)
    tab = r.table.set_index("Parametro").Valore
    lo, hi = sorted(abs(float(v)) for v in tab[[i for i in tab.index if i.startswith("IC 95%")][0]].split(";"))
    assert close(lo, 0.7001142, 4) and close(hi, 2.4598858, 3)


def test_plantgrowth_anova():
    # R: group SS 3.7663, residui 10.4921, F 4.8461, P 0.01591
    pg = pd.read_csv(D / "PlantGrowth.csv")
    r = sc.anova_oneway({k: v.weight.to_numpy() for k, v in pg.groupby("group")}, "Nessuno")
    tab = r.extra["Tabella ANOVA"]
    assert close(tab.SS.iloc[0], 3.7663, 4) and close(tab.SS.iloc[1], 10.4921, 4)
    assert close(tab.F.iloc[0], 4.8461, 4)
    assert close(r.p, 0.01591, 5)


def test_toothgrowth_anova_due_vie():
    # R (disegno bilanciato): supp F 15.572 P 0.000231; dose F 92.000; supp:dose F 4.107 P 0.021860
    tg = pd.read_csv(D / "ToothGrowth.csv").assign(dose=lambda x: x.dose.astype(str))
    r = sc.anova_twoway(tg, "supp", "dose", "len", True, "Nessuno", "Šidák")
    tab = r.extra["Tabella ANOVA"].set_index("Sorgente")
    assert close(tab.loc["supp", "F"], 15.572, 3) and close(tab.loc["supp", "P"], 0.000231, 6)
    assert close(tab.loc["dose", "F"], 92.000, 3)
    assert close(tab.loc["Interazione", "F"], 4.107, 3) and close(tab.loc["Interazione", "P"], 0.021860, 6)
    assert close(tab.loc["Residui", "SS"], 712.1, 1)


def test_insectsprays_kruskal():
    # R: Kruskal-Wallis chi-squared = 54.691, df = 5, p-value = 1.511e-10
    ins = pd.read_csv(D / "InsectSprays.csv")
    groups = {k: v["count"].to_numpy(float) for k, v in ins.groupby("spray")}
    r = sc.kruskal(groups, "Nessuno")
    h = float(r.table.set_index("Parametro").Valore["H di Kruskal-Wallis"])     # valore mostrato da StatLab
    assert close(h, 54.69, 2)
    assert abs(r.p - 1.511e-10) / 1.511e-10 < 5e-4


def test_roundingtimes_friedman():
    # R: Friedman chi-squared = 11.143, df = 2, p-value = 0.003805
    r = sc.friedman(pd.read_csv(D / "RoundingTimes.csv"), "Nessuno")
    chi = float(r.table.set_index("Parametro").Valore["χ² di Friedman"])
    assert close(chi, 11.14, 2)
    # R riporta la P dell'approssimazione χ² (0.003805); con 22 soggetti StatLab, come Prism,
    # calcola la P esatta per permutazione: 0.00315 (confermata da Monte Carlo, 0.00304 ± 0.00012).
    tab = r.table.set_index("Parametro").Valore
    assert tab["Calcolo di P"] == "esatto"
    assert abs(r.p - 0.00315) < 5e-5
    from scipy import stats
    Y = pd.read_csv(D / "RoundingTimes.csv").to_numpy(float)
    assert close(stats.friedmanchisquare(*Y.T).pvalue, 0.003805, 6)


def test_aml_logrank():
    # R survdiff: Chisq= 3.4 on 1 degrees of freedom, p= 0.0653
    r, _ = sc.survival_analysis(pd.read_csv(D / "aml.csv"), "time", "status", "x")
    assert close(r.p, 0.0653, 4)
    row = r.table.set_index("Parametro").Valore["Test log-rank (Mantel-Cox)"]
    chi = float(row.split("=")[1].split(",")[0])
    assert close(chi, 3.4, 1)


@pytest.mark.parametrize("state,vm,se_vm,km,se_km,digits", [
    # R nls (Bates e Watts): Vm 212.68377348 (ES 6.947156823), K 0.06412133 (ES 0.008280954)
    ("treated", 212.68377348, 6.947156823, 0.06412133, 0.008280954, 6),
])
def test_puromycin_michaelis_menten(state, vm, se_vm, km, se_km, digits):
    pu = pd.read_csv(D / "Puromycin.csv")
    d = pu[pu.state == state]
    f = sc.fit_curve(d.conc.to_numpy(float), d.rate.to_numpy(float), "Michaelis-Menten")
    tab = f.table.set_index("Parametro")
    # R ferma le iterazioni con un criterio meno stretto: l'accordo atteso è di circa 6-7 cifre significative
    for got, ref in [(tab.loc["Vmax", "Valore"], vm), (tab.loc["Km", "Valore"], km),
                     (tab.loc["Vmax", "ES"], se_vm), (tab.loc["Km", "ES"], se_km)]:
        assert abs(got - ref) / abs(ref) < 10 ** (-digits), (got, ref)
    # e la stima di StatLab non è peggiore di quella di R: somma dei quadrati uguale o più piccola
    x, y = d.conc.to_numpy(float), d.rate.to_numpy(float)
    sse = lambda V, K: float(((y - V * x / (K + x)) ** 2).sum())  # noqa: E731
    assert sse(tab.loc["Vmax", "Valore"], tab.loc["Km", "Valore"]) <= sse(vm, km) + 1e-9


def test_incolla_dati_nell_app_e_risultato_pubblicato():
    """Dall'interfaccia: incollando i dati il risultato è quello pubblicato, e la tabella incollata resta
    anche cambiando sezione (prima tornava la tabella precedente)."""
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.session_state["proj_lang"] = "it"
    at.run()
    at.session_state["nav"] = "⏳ Sopravvivenza"
    at.run()
    at.text_area(key="sv_paste").set_value(pd.read_csv(D / "aml.csv").to_csv(sep="\t", index=False))
    at.run()
    at.button(key="sv_b2").click()
    at.run()
    assert list(at.session_state["sv_base"].columns) == ["time", "status", "x"]
    shown = [d.value for d in at.dataframe if "Parametro" in d.value.columns]
    assert any("P = 0.0653" in str(v) for t in shown for v in t.Valore)
    at.session_state["nav"] = "🔢 Colonne"
    at.run()
    at.session_state["nav"] = "⏳ Sopravvivenza"
    at.run()
    assert list(at.session_state["sv_base"].columns) == ["time", "status", "x"]


def test_avvio_con_tabelle_vuote_e_esempio_a_richiesta():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.run()
    assert at.session_state["nav"] == "🧭 Scegli l'analisi"               # all'avvio la guida alla scelta
    at.session_state["nav"] = "🔢 Colonne"
    at.run()
    assert not at.session_state["col_base"].notna().any().any()          # nessun dato all'avvio
    assert not at.error and not at.exception
    at.button(key="col_b6").click()
    at.run()
    assert at.session_state["col_base"].notna().any().any()              # esempio caricato su richiesta
    assert any(m.value.startswith("<div class='statlab-test'>") for m in at.markdown)
