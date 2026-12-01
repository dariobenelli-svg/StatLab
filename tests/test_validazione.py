"""
Validazione di StatLab contro implementazioni di riferimento (scipy, statsmodels,
scikit-posthocs) e contro valori pubblicati. Esegui con:  python -m pytest tests -q
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stats_core as sc  # noqa: E402

rng = np.random.default_rng(1)
G = {"Ctrl": rng.normal(10, 2, 8), "A": rng.normal(12, 2, 7), "B": rng.normal(15, 3, 9),
     "C": rng.normal(11, 1.5, 6)}


def P(res):
    return res.p


def test_ttest():
    a, b = G["Ctrl"], G["A"]
    assert np.isclose(P(sc.ttest_unpaired("Ctrl", a, "A", b)), stats.ttest_ind(a, b).pvalue)
    assert np.isclose(P(sc.ttest_unpaired("Ctrl", a, "A", b, welch=True)),
                      stats.ttest_ind(a, b, equal_var=False).pvalue)


def test_paired_and_wilcoxon():
    m = pd.DataFrame({"Prima": G["Ctrl"][:6], "Dopo": G["C"]})
    assert np.isclose(P(sc.ttest_paired(m)), stats.ttest_rel(m.Prima, m.Dopo).pvalue)
    assert np.isclose(P(sc.wilcoxon_paired(m)), stats.wilcoxon(m.Dopo, m.Prima).pvalue)


def test_mannwhitney():
    a, b = G["Ctrl"], G["B"]
    assert np.isclose(P(sc.mann_whitney("x", a, "y", b)),
                      stats.mannwhitneyu(a, b, alternative="two-sided").pvalue)


def test_anova_and_tukey():
    r = sc.anova_oneway(G)
    assert np.isclose(r.p, stats.f_oneway(*G.values()).pvalue)
    from statsmodels.stats.multicomp import pairwise_tukeyhsd
    vals = np.concatenate(list(G.values()))
    labs = np.concatenate([[k] * len(v) for k, v in G.items()])
    ref = pairwise_tukeyhsd(vals, labs)
    refd = {tuple(sorted((g1, g2))): p for g1, g2, p in
            zip(ref._multicomp.pairindices[0], ref._multicomp.pairindices[1], ref.pvalues)}
    names = list(ref.groupsunique)
    refd = {tuple(sorted((names[i], names[j]))): p for (i, j), p in refd.items()}
    for _, row in r.posthoc.iterrows():
        assert np.isclose(row["P corretto"], refd[tuple(sorted((row.G1, row.G2)))], atol=2e-3)


def test_welch_anova():
    from statsmodels.stats.oneway import anova_oneway
    ref = anova_oneway(list(G.values()), use_var="unequal")
    assert np.isclose(sc.welch_anova(G).p, ref.pvalue)


def test_kruskal_dunn():
    import scikit_posthocs as sp
    r = sc.kruskal(G)
    assert np.isclose(r.p, stats.kruskal(*G.values()).pvalue)
    long = pd.DataFrame({"v": np.concatenate(list(G.values())),
                         "g": np.concatenate([[k] * len(v) for k, v in G.items()])})
    ref = sp.posthoc_dunn(long, val_col="v", group_col="g", p_adjust="bonferroni")
    for _, row in r.posthoc.iterrows():
        assert np.isclose(row["P corretto"], ref.loc[row.G1, row.G2])


def test_pooled_sidak_bonferroni():
    names, data = list(G), list(G.values())
    k = len(data)
    N = sum(len(d) for d in data)
    mse = sum(((d - d.mean()) ** 2).sum() for d in data) / (N - k)
    ph = sc.posthoc_pooled(names, data, "bonferroni")
    a, b = data[0], data[1]
    t = (a.mean() - b.mean()) / np.sqrt(mse * (1 / len(a) + 1 / len(b)))
    p = min(1, 2 * stats.t.sf(abs(t), N - k) * 6)
    assert np.isclose(ph.iloc[0]["P corretto"], p)


def test_rm_anova():
    from statsmodels.stats.anova import AnovaRM
    m = pd.DataFrame(rng.normal(0, 1, (7, 4)) + np.array([0, 0.5, 1, 1.2]) + rng.normal(0, 2, (7, 1)),
                     columns=["T0", "T1", "T2", "T3"])
    r = sc.anova_rm(m, gg=False)
    long = m.reset_index().melt(id_vars="index", var_name="c", value_name="y")
    ref = AnovaRM(long, "y", "index", within=["c"]).fit().anova_table
    assert np.isclose(r.p, ref["Pr > F"].iloc[0])
    f = sc.friedman(m)
    ref_f = stats.friedmanchisquare(*[m[c] for c in m])
    tab = f.table.set_index("Parametro").Valore
    assert np.isclose(float(tab["χ² di Friedman"]), ref_f.statistic, rtol=1e-3)
    # con 7 soggetti la P è esatta: controllo contro un Monte Carlo sulle permutazioni entro soggetto
    assert tab["Calcolo di P"] == "esatto"
    R = np.apply_along_axis(stats.rankdata, 1, m.to_numpy(float))
    obs = (R.sum(0) ** 2).sum()
    g = np.random.default_rng(11)
    perm = np.argsort(g.random((100_000,) + R.shape), axis=2)
    Rp = np.take_along_axis(np.broadcast_to(R, (100_000,) + R.shape), perm, 2)
    p_mc = ((Rp.sum(1) ** 2).sum(1) >= obs - 1e-9).mean()
    assert abs(f.p - p_mc) < 0.006


def test_gg_epsilon_known():
    # dati sferici perfetti -> epsilon vicino a 1, mai sotto il limite inferiore
    m = pd.DataFrame(rng.normal(0, 1, (30, 3)), columns=list("abc"))
    r = sc.anova_rm(m)
    eps = float(r.table.set_index("Parametro").loc["Epsilon di Greenhouse-Geisser", "Valore"])
    assert 0.5 <= eps <= 1


def test_twoway():
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm
    rows = []
    for a in ["0h", "24h", "48h"]:
        for i, b in enumerate(["shCTRL", "sheIF6"]):
            for v in rng.normal(10 + i * (a != "0h") * 3, 1, 4):
                rows.append((a, b, v))
    df = pd.DataFrame(rows, columns=["Tempo", "Linea", "Val"])
    r = sc.anova_twoway(df, "Tempo", "Linea", "Val")
    d = df.rename(columns={"Tempo": "A", "Linea": "B", "Val": "Y"})
    ref = anova_lm(smf.ols("Y ~ C(A)*C(B)", d).fit(), typ=2)  # bilanciato: II == III
    t = r.extra["Tabella ANOVA"].set_index("Sorgente")
    assert np.isclose(t.loc["Interazione", "P"], ref.loc["C(A):C(B)", "PR(>F)"])
    assert np.isclose(t.loc["Tempo", "P"], ref.loc["C(A)", "PR(>F)"])
    assert len(r.posthoc) == 3


def test_fit_4pl_recovers_parameters():
    x = np.repeat(np.log10([1e-9, 3e-9, 1e-8, 3e-8, 1e-7, 3e-7, 1e-6, 3e-6]), 3)
    y = sc._f4pl(x, 5, 95, -7.3, 1.2) + rng.normal(0, 2, x.size)
    f = sc.fit_curve(x, y, "Dose-risposta, pendenza variabile (4 parametri)")
    assert abs(f.params[2] + 7.3) < 0.1 and abs(f.params[3] - 1.2) < 0.3
    assert f.lo[2] < -7.3 < f.hi[2]
    xi = f.interpolate([50])
    assert abs(xi[0] - (-7.3)) < 0.15


def test_linear_matches_linregress():
    x = np.arange(10.0)
    y = 2 * x + 1 + rng.normal(0, 0.5, 10)
    f = sc.fit_curve(x, y, "Retta (regressione lineare)")
    lr = stats.linregress(x, y)
    assert np.isclose(f.params[0], lr.slope) and np.isclose(f.se[0], lr.stderr)
    assert np.isclose(f.r2, lr.rvalue ** 2)


def test_decay_and_compare():
    x = np.tile(np.linspace(0, 10, 11), 3)
    y1 = sc._f_decay(x, 100, 10, 0.4) + rng.normal(0, 2, x.size)
    y2 = sc._f_decay(x, 100, 10, 0.15) + rng.normal(0, 2, x.size)
    f = sc.fit_curve(x, y1, "Decadimento esponenziale a una fase")
    assert abs(f.params[2] - 0.4) < 0.05
    c = sc.compare_fits([(x, y1), (x, y2)], "Decadimento esponenziale a una fase")
    assert c["P"] < 1e-4


def test_logrank_matches_statsmodels():
    from statsmodels.duration.survfunc import survdiff, SurvfuncRight
    t = np.r_[rng.exponential(10, 25), rng.exponential(18, 25)].round(1) + 0.1
    e = (rng.uniform(size=50) < 0.8).astype(float)
    g = np.array(["A"] * 25 + ["B"] * 25)
    _, chi, _, p, _, _ = sc.logrank(t, e, g)
    chi_ref, p_ref = survdiff(t, e, g)
    assert np.isclose(chi, chi_ref) and np.isclose(p, p_ref)
    _, chi_gb, _, _, _, _ = sc.logrank(t, e, g, weight="gb")
    assert np.isclose(chi_gb, survdiff(t, e, g, weight_type="gb")[0])
    c = sc.km_curve(t[:25], e[:25])
    sf = SurvfuncRight(t[:25], e[:25])
    assert np.allclose(c["S"][1:], sf.surv_prob)


def test_three_group_logrank():
    from statsmodels.duration.survfunc import survdiff
    t = rng.exponential(10, 45).round(1) + 0.1
    e = (rng.uniform(size=45) < 0.8).astype(float)
    g = np.repeat(["a", "b", "c"], 15)
    _, chi, df, p, _, _ = sc.logrank(t, e, g)
    assert df == 2 and np.isclose(chi, survdiff(t, e, g)[0])


def test_comma_decimals():
    s = pd.Series(["1,5", "2.5", "", None, "abc"])
    v = sc.to_numeric(s)
    assert v.iloc[0] == 1.5 and v.iloc[1] == 2.5 and v.isna().sum() == 3


def test_games_howell_matches_pingouin():
    pg = pytest.importorskip("pingouin")
    long = pd.DataFrame({"v": np.concatenate(list(G.values())),
                         "g": np.concatenate([[k] * len(v) for k, v in G.items()])})
    ref = pg.pairwise_gameshowell(long, dv="v", between="g")
    refd = {frozenset((a, b)): p for a, b, p in zip(ref.A, ref.B, ref.pval)}
    for _, row in sc.welch_anova(G).posthoc.iterrows():
        assert np.isclose(row["P corretto"], refd[frozenset((row.G1, row.G2))], atol=1e-6)


# ------------------------------------------------------------------ nuove funzioni (v2)

def _mixed_data(seed=3, sizes=(("WT", 6), ("KO", 5), ("KI", 7))):
    r = np.random.default_rng(seed)
    rows = []
    for g, n in sizes:
        for s in range(n):
            base = r.normal(0, 1)
            for t, eff in [("0h", 0), ("24h", 1), ("48h", 2), ("72h", 2.5)]:
                rows.append((f"{g}{s}", g, t, base + eff * (1.5 if g == "KO" else 1) + r.normal(0, 0.7)))
    return pd.DataFrame(rows, columns=["Sogg", "Geno", "Tempo", "Y"])


def test_anova_mista_vs_pingouin():
    pg = pytest.importorskip("pingouin")
    df = _mixed_data()
    for corr in (False, True):
        r, _ = sc.anova_twoway_rm(df, "Sogg", "Geno", "Tempo", "Y", "mixed", "Nessuno", gg=corr)
        t = r.extra["Tabella ANOVA"].dropna(subset=["F"]).reset_index(drop=True)
        ref = pg.mixed_anova(data=df, dv="Y", within="Tempo", between="Geno", subject="Sogg", correction=corr)
        assert np.allclose(t.F, ref.F)
        if corr:
            assert np.isclose(t.P[1], ref["p_GG_corr"][1]) and np.isclose(t.P[2], ref["p_GG_corr"][2])
        else:
            assert np.allclose(t.P, ref["p_unc"])


def test_anova_entrambi_ripetuti_vs_statsmodels_e_pingouin():
    from statsmodels.stats.anova import AnovaRM
    r0 = np.random.default_rng(4)
    rows = [(f"E{s}", a, t, r0.normal(0, 1) + ea + et + r0.normal(0, .5))
            for s in range(8) for a, ea in [("c", 0), ("k", -.8)] for t, et in [("0", 0), ("1", 1), ("2", 1.6)]]
    df = pd.DataFrame(rows, columns=["E", "A", "B", "Y"])
    r, _ = sc.anova_twoway_rm(df, "E", "A", "B", "Y", "both", "B entro A", gg=False)
    t = r.extra["Tabella ANOVA"].dropna(subset=["F"])
    ref = AnovaRM(df, "Y", "E", within=["A", "B"]).fit().anova_table
    assert np.allclose(t.F, ref["F Value"]) and np.allclose(t.P, ref["Pr > F"])
    pg = pytest.importorskip("pingouin")
    rg, _ = sc.anova_twoway_rm(df, "E", "A", "B", "Y", "both", "Nessuno", gg=True)
    tg = rg.extra["Tabella ANOVA"].dropna(subset=["F"])
    refg = pg.rm_anova(data=df, dv="Y", within=["A", "B"], subject="E")
    assert np.allclose(tg["Epsilon GG"], refg.eps) and np.allclose(tg.P, refg["p_GG_corr"])
    assert len(r.posthoc) == 6


def test_anova_mista_rifiuta_disegno_sbagliato():
    df = _mixed_data()
    with pytest.raises(ValueError):
        sc.anova_twoway_rm(df, "Sogg", "Tempo", "Geno", "Y", "mixed")


def test_normalizzazioni():
    df = pd.DataFrame({"C": [2.0, 4.0], "T": [4.0, 4.0]})
    assert np.allclose(sc.normalize_columns(df, "Percentuale del controllo", "C")["T"], [400 / 3, 400 / 3])
    assert np.allclose(sc.normalize_columns(df, "Percentuale del controllo", "C")["C"], [200 / 3, 400 / 3])
    assert np.allclose(sc.normalize_columns(df, "Fold change rispetto al controllo", "C", rowwise=True)["T"], [2, 1])
    assert np.allclose(sc.normalize_columns(df, "log2 fold change rispetto al controllo", "C", rowwise=True)["T"], [1, 0])
    d = pd.DataFrame({"A": pd.Categorical(["t0", "t0", "t1", "t1"]), "B": pd.Categorical(["c", "k", "c", "k"]),
                      "Y": [2.0, 3.0, 4.0, 2.0], "S": ["e"] * 4})
    n = sc.normalize_long(d, "Percentuale del controllo", "B", "c")
    assert np.allclose(n.Y, [100, 150, 100, 50])


def test_test_a_un_campione():
    g = {"A": np.array([110., 120, 105, 130]), "B": np.array([95., 102, 99, 104])}
    r = sc.one_sample_tests(g, 100)
    raw = [stats.ttest_1samp(v, 100).pvalue for v in g.values()]
    assert np.allclose(r.posthoc.P, raw)
    from statsmodels.stats.multitest import multipletests
    assert np.allclose(r.posthoc["P corretto"], multipletests(raw, method="holm-sidak")[1])


def test_correlazione():
    x = rng.normal(0, 1, 20)
    y = x * 0.7 + rng.normal(0, 0.5, 20)
    r = sc.correlation(x, y)
    assert np.isclose(r.p, stats.pearsonr(x, y).pvalue)
    yh, lo, hi = sc.regression_band(x, y, np.array([0.0]))
    assert lo[0] < yh[0] < hi[0]


def test_volcano():
    from statsmodels.stats.multitest import multipletests
    r0 = np.random.default_rng(9)
    A = 2 ** (r0.normal(10, 1, (200, 1)) + r0.normal(0, 0.1, (200, 3)))
    B = 2 ** (np.log2(A) + np.r_[np.full(20, 2.0), np.zeros(180)][:, None] + r0.normal(0, .1, (200, 3)))
    df = pd.DataFrame(np.hstack([A, B]), columns=["c1", "c2", "c3", "t1", "t2", "t3"])
    df.insert(0, "id", [f"g{i}" for i in range(200)])
    v = sc.volcano_from_replicates(df, "id", ["c1", "c2", "c3"], ["t1", "t2", "t3"])
    p0 = stats.ttest_ind(np.log2(B[0]), np.log2(A[0]), equal_var=False).pvalue
    assert np.isclose(v.P[0], p0)
    assert np.allclose(v["P aggiustato (BH)"], multipletests(v.P, method="fdr_bh")[1])
    v = sc.classify_volcano(v, 1, 0.05)
    assert (v.Esito[:20] == "Aumentato").sum() >= 15 and (v.Esito[20:] == "Aumentato").sum() <= 2


# ------------------------------------------------------------------ v3: tabella stile Prism e controlli

def _wide_example():
    r0 = np.random.default_rng(11)
    rows = {"Tempo": ["0 h", "24 h", "48 h"]}
    for g, k in [("WT", 1.0), ("KO", 0.5)]:
        for j in range(1, 5):
            e = r0.normal(0, .1)
            rows[f"{g} {j}"] = [1 + t * k + e + r0.normal(0, .05) for t in range(3)]
    return pd.DataFrame(rows)


def test_tabella_prism_in_formato_lungo():
    w = _wide_example()
    long, groups = sc.wide_grouped_to_long(w, 4, "Tempo", "Genotipo", "Y")
    assert groups == ["WT", "KO"] and len(long) == 24
    assert np.isclose(long[(long.Tempo == "24 h") & (long.Genotipo == "KO") & (long._replica == 3)].Y.iloc[0],
                      w.loc[1, "KO 3"])


def test_tabella_prism_stessi_risultati_del_formato_lungo():
    w = _wide_example()
    long, _ = sc.wide_grouped_to_long(w, 4, "Tempo", "Genotipo", "Y")
    both = sc.assign_subjects(long, "Tempo", "Genotipo", "both")
    r1, _ = sc.anova_twoway_rm(both, "Soggetto", "Tempo", "Genotipo", "Y", "both", "Nessuno")
    manual = long.assign(Esp="E" + long._replica.astype(str))
    r2, _ = sc.anova_twoway_rm(manual, "Esp", "Tempo", "Genotipo", "Y", "both", "Nessuno")
    assert np.allclose(r1.extra["Tabella ANOVA"].F.dropna(), r2.extra["Tabella ANOVA"].F.dropna())
    # tempo ripetuto (righe), genotipo tra soggetti: ogni sottocolonna è un soggetto
    mixed = sc.assign_subjects(long, "Tempo", "Genotipo", "mixed", "A")
    assert mixed.Soggetto.nunique() == 8
    r3, _ = sc.anova_twoway_rm(mixed, "Soggetto", "Genotipo", "Tempo", "Y", "mixed", "Nessuno")
    assert r3.extra["Tabella ANOVA"].F.notna().sum() == 3


def test_controlli_disegno():
    g = {"A": np.array([1., 2, 3]), "B": np.array([4., 5, 6])}
    msgs = " ".join(m for _, m in sc.design_checks(g, parametric=False))
    assert "non può mai dare" in msgs            # Mann-Whitney 3 vs 3: P minimo 0.1
    assert np.isclose(sc._min_p_mann_whitney(3, 3), 0.1)
    assert stats.mannwhitneyu([1, 2, 3], [4, 5, 6], alternative="two-sided").pvalue >= 0.1 - 1e-12
    msgs2 = " ".join(m for _, m in sc.design_checks({"A": np.array([1., 2]), "B": np.array([3., 4])}))
    assert "Solo 2 valori" in msgs2
    msgs3 = " ".join(m for _, m in sc.design_checks({"C": np.array([100., 100, 100]), "T": np.array([120., 130, 110])},
                                                    rowwise_control="C"))
    assert "non ha variabilità" in msgs3


# ------------------------------------------------------------------ v4: dati annidati (SuperPlot)

def _sim_nested(seed=4, n=40, reps=4, eff=0.6, unbalanced=False, paired=False, k=3):
    r0 = np.random.default_rng(seed)
    rows = []
    for c, e in [("Ctrl", 0), ("T1", eff), ("T2", eff / 3)][:k]:
        for r in range(reps):
            rid = f"E{r}" if paired else f"{c}-{r}"
            b = r0.normal(0, 0.5)
            m = n + (int(r0.integers(-15, 15)) if unbalanced else 0)
            rows += [(c, rid, v) for v in r0.normal(e + b, 1, m)]
    return pd.DataFrame(rows, columns=["Cond", "Rep", "Y"])


def test_annidata_bilanciata_uguale_al_test_sulle_medie():
    res, _ = sc.nested_analysis(_sim_nested(), "Cond", "Rep", "Y")
    assert np.isclose(res.p, res.vc["p"])
    means = _sim_nested().groupby(["Cond", "Rep"]).Y.mean().reset_index()
    ref = stats.f_oneway(*[g.Y for _, g in means.groupby("Cond")]).pvalue
    assert np.isclose(res.p, ref)


def test_annidata_sbilanciata_somme_dei_quadrati():
    import statsmodels.formula.api as smf
    df = _sim_nested(unbalanced=True)
    vc = sc.variance_components(sc.prepare_nested(df, "Cond", "Rep", "Y"))
    df = df.assign(U=df.Cond + "|" + df.Rep)
    ref_u = smf.ols("Y ~ C(Cond)", df).fit().ssr - smf.ols("Y ~ C(U)", df).fit().ssr
    assert np.isclose(vc["ss_u"], ref_u)
    assert np.isclose(vc["ss_w"], smf.ols("Y ~ C(U)", df).fit().ssr)
    assert np.isclose(vc["ss_c"] + vc["ss_u"] + vc["ss_w"], ((df.Y - df.Y.mean()) ** 2).sum())


def test_annidata_appaiata():
    df = _sim_nested(paired=True, k=2)
    res, _ = sc.nested_analysis(df, "Cond", "Rep", "Y", paired=True)
    m = df.groupby(["Rep", "Cond"]).Y.mean().unstack()
    assert np.isclose(res.p, stats.ttest_rel(m["Ctrl"], m["T1"]).pvalue)
    with pytest.raises(ValueError):
        sc.nested_analysis(_sim_nested(), "Cond", "Rep", "Y", paired=True)


def test_pseudoreplicazione_falsi_positivi():
    fp_ok = fp_naive = 0
    for s in range(200):
        res, _ = sc.nested_analysis(_sim_nested(seed=100 + s, n=50, reps=3, eff=0, k=2), "Cond", "Rep", "Y")
        fp_ok += res.p < 0.05
        fp_naive += res.naive["p"] < 0.05
    assert fp_ok / 200 < 0.10 and fp_naive / 200 > 0.30
