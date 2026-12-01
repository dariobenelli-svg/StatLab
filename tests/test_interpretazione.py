"""Interpretazione dei risultati: dimensioni dell'effetto e lettura dei non significativi."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import interpret as ip  # noqa: E402
import stats_core as sc  # noqa: E402


def test_hedges_g_e_ic():
    a, b = np.array([5., 6, 7, 8]), np.array([1., 2, 3, 4])
    g, lo, hi = ip.hedges_g(a, b)
    sp = np.sqrt((3 * a.var(ddof=1) + 3 * b.var(ddof=1)) / 6)
    assert np.isclose(g, 4 / sp * (1 - 3 / (4 * 8 - 9))) and lo < g < hi


def test_rank_biserial():
    a, b = np.array([5., 6, 7]), np.array([1., 2, 3])
    assert np.isclose(ip.rank_biserial(a, b), 1.0) and np.isclose(ip.rank_biserial(b, a), -1.0)
    assert np.isclose(ip.rank_biserial_paired([1, 2, 3]), 1.0)


def test_diff_ci_come_il_test_t():
    rng = np.random.default_rng(1)
    a, b = rng.normal(0, 1, 8), rng.normal(1, 2, 6)
    for welch in (False, True):
        lo, hi = ip.diff_ci(b, a, welch)
        res = stats.ttest_ind(b, a, equal_var=not welch)
        ci = res.confidence_interval(0.95)
        assert np.isclose(lo, ci.low) and np.isclose(hi, ci.high)


def test_non_significativo_con_intervallo_largo():
    g = {"C": np.array([1.0, 1.4, 0.8]), "T": np.array([1.3, 1.9, 1.0])}
    r = sc.ttest_unpaired("C", g["C"], "T", g["T"])
    txt = " ".join(ip.columns(r, g))
    assert "non vuol dire che non ci sia" in txt and "largo" in txt


def test_non_significativo_con_intervallo_stretto():
    rng = np.random.default_rng(3)
    g = {"C": rng.normal(10, .5, 40), "T": rng.normal(10.05, .5, 40)}
    r = sc.ttest_unpaired("C", g["C"], "T", g["T"])
    txt = " ".join(ip.columns(r, g))
    assert "stretto" in txt and "largo" not in txt


def test_significativo_e_riferimento_a_destra():
    g = {"Controllo": np.array([1., 1.1, .9, 1.05]), "A": np.array([2., 2.1, 1.9, 2.2]),
         "B": np.array([1.5, 1.6, 1.4, 1.55])}
    r = sc.anova_oneway(g)
    lines = ip.columns(r, g)
    assert any(l.startswith("**A vs Controllo**") for l in lines)
    assert all(not l.startswith("**Controllo vs") for l in lines)
    assert "non comprende lo zero" in " ".join(lines)


def test_altre_sezioni_non_falliscono():
    rng = np.random.default_rng(2)
    x = rng.normal(0, 1, 15)
    assert ip.correlation(sc.correlation(x, x + rng.normal(0, 1, 15)))
    t = np.r_[rng.exponential(10, 20), rng.exponential(20, 20)].round(1) + .1
    df = pd.DataFrame({"t": t, "e": (rng.uniform(size=40) < .8).astype(int), "g": ["a"] * 20 + ["b"] * 20})
    res, curves = sc.survival_analysis(df, "t", "e", "g")
    assert any("Hazard ratio" in s for s in ip.survival(res, curves))


# ---------------------------------------------------------------- confronti non parametrici (dati pubblici)
_D = Path(__file__).resolve().parent / "dati_pubblici"


def test_appaiati_non_parametrici_descrivono_le_differenze_appaiate():
    """RoundingTimes (Friedman + Dunn): si riporta la mediana delle differenze giocatore per giocatore, con lo
    stesso segno dell'r, non la differenza tra le mediane dei gruppi (che qui ha segno opposto)."""
    rt = pd.read_csv(_D / "RoundingTimes.csv")
    r = sc.friedman(rt, "Dunn (tutti contro tutti)")
    lines = ip.columns(r, {c: rt[c].to_numpy() for c in rt}, "Dati appaiati o misure ripetute", False, rt)
    na = [l for l in lines if l.startswith("**Narrow Angle vs Round Out**")][0]
    assert "mediana delle differenze appaiate" in na and "−0.05" in na and "r rank-biserial = -0.2456" in na
    assert "più alto in 6 coppie su 22, più basso in 12 e uguale in 4" in na
    assert any("ranghi di Friedman" in l for l in lines)


def test_indipendenti_non_parametrici_percentuale_e_segni_opposti():
    ins = pd.read_csv(_D / "InsectSprays.csv")
    g = {k: v["count"].to_numpy(float) for k, v in ins.groupby("spray")}
    r = sc.kruskal(g, "Dunn (tutti contro tutti)")
    lines = ip.columns(r, g, "Gruppi indipendenti", False)
    fb = [l for l in lines if l.startswith("**F vs B**")][0]
    rb = ip.rank_biserial(g["F"], g["B"])
    assert f"{(rb + 1) / 2 * 100:.1f}%" in fb                    # r = 2·P(F > B) − 1, pari contati a metà
    assert "direzioni opposte" in fb                             # mediana più bassa ma r positivo
    fa = [l for l in lines if l.startswith("**F vs A**")][0]
    assert "direzioni opposte" not in fa


def test_frasi_non_parametriche_tradotte():
    import i18n
    i18n.set_lang("en")
    i18n.MISSING.clear()
    rt = pd.read_csv(_D / "RoundingTimes.csv")
    r = sc.friedman(rt, "Dunn (tutti contro tutti)")
    lines = ip.columns(r, {c: rt[c].to_numpy() for c in rt}, "Dati appaiati o misure ripetute", False, rt)
    assert any("median of the paired differences" in l for l in lines)
    assert not i18n.MISSING, sorted(i18n.MISSING)


def test_anova_due_vie_dimensione_effetto_nei_confronti():
    tg = pd.read_csv(_D / "ToothGrowth.csv").assign(dose=lambda x: x.dose.map(lambda d: f"{d:g} mg"))
    r = sc.anova_twoway(tg, "dose", "supp", "len", True, "B entro A", "Šidák")
    data = pd.DataFrame({"A": tg.dose.astype(str), "B": tg.supp.astype(str), "Y": tg.len})
    lines = ip.twoway(r, "Nessuna", "dose", "supp", data)
    l05 = [l for l in lines if l.startswith("**0.5 mg / VC vs 0.5 mg / OJ**")][0]
    oj, vc = tg[(tg.dose == "0.5 mg") & (tg.supp == "OJ")].len, tg[(tg.dose == "0.5 mg") & (tg.supp == "VC")].len
    g = ip.hedges_g(vc.to_numpy(), oj.to_numpy())[0]
    assert "g di Hedges" in l05 and sc.fmt(g) in l05 and abs(g + 1.358) < 0.01


def test_anova_due_vie_misure_ripetute_usa_dz():
    from test_validazione import _mixed_data
    df = _mixed_data()
    res, _ = sc.anova_twoway_rm(df, "Sogg", "Geno", "Tempo", "Y", "mixed", "B entro A", "Šidák", True)
    data = pd.DataFrame({"A": df.Geno.astype(str), "B": df.Tempo.astype(str), "Y": df.Y, "S": df.Sogg.astype(str)})
    lines = [l for l in ip.twoway(res, "Nessuna", "Geno", "Tempo", data) if l.startswith("**") and
             " vs " in l.split("**")[1]]
    within = [l for l in lines if " vs WT / " in l and l.startswith("**WT /")]
    assert within and all("d_z" in l for l in within)            # stessi soggetti: d_z
    res, _ = sc.anova_twoway_rm(df, "Sogg", "Geno", "Tempo", "Y", "mixed", "A entro B", "Šidák", True)
    lines = [l for l in ip.twoway(res, "Nessuna", "Geno", "Tempo", data) if l.startswith("**") and
             " vs " in l.split("**")[1]]
    assert lines and all("g di Hedges" in l for l in lines)       # soggetti diversi: g di Hedges


class _HR:
    p = 0.01

    def __init__(self, hr):
        self.hr = hr


def test_hazard_ratio_in_percentuale():
    aml = pd.read_csv(_D / "aml.csv")
    r, c = sc.survival_analysis(aml, "time", "status", "x")
    txt = " ".join(ip.survival(r, c))
    hr, lo, hi = r.hr[:3]
    assert f"ridotto di circa {round((1 - hr) * 100)}%" in txt and f"fino a {round((1 - lo) * 100)}%" in txt
    assert f"fino a {round((hi - 1) * 100)}%" in txt and "largo" in txt and round((1 - hr) * 100) == 56
    txt = " ".join(ip.survival(_HR((1.3, 0.8, 2.6, "A", "B")), {}))
    assert "2.60 volte quello in B" in txt and "più alto" not in txt and "largo" in txt
    txt = " ".join(ip.survival(_HR((1.05, 0.9, 1.2, "A", "B")), {}))
    assert "relativamente stretto" in txt
    txt = " ".join(ip.survival(_HR((0.4, 0.25, 0.65, "A", "B")), {}))
    assert "tra 35% e 75%" in txt


def test_nuove_frasi_tradotte():
    import i18n
    i18n.set_lang("en")
    i18n.MISSING.clear()
    aml = pd.read_csv(_D / "aml.csv")
    r, c = sc.survival_analysis(aml, "time", "status", "x")
    ip.survival(r, c)
    for hr in [(1.3, 0.8, 2.6, "A", "B"), (1.05, 0.9, 1.2, "A", "B"), (0.4, 0.25, 0.65, "A", "B"),
               (1.4, 1.1, 1.8, "A", "B"), (3.0, 1.5, 6.0, "A", "B"), (1.0, 0.8, 1.25, "A", "B")]:
        ip.survival(_HR(hr), {})
    tg = pd.read_csv(_D / "ToothGrowth.csv").assign(dose=lambda x: x.dose.astype(str))
    rr = sc.anova_twoway(tg, "dose", "supp", "len", True, "B entro A", "Šidák")
    ip.twoway(rr, "Nessuna", "dose", "supp", pd.DataFrame({"A": tg.dose, "B": tg.supp, "Y": tg.len}))
    assert not i18n.MISSING, sorted(i18n.MISSING)
