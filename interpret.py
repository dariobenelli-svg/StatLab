"""
StatLab, interpretazione dei risultati in linguaggio semplice.

Principi:
* ogni differenza è riportata con il suo intervallo di confidenza al 95%, nelle unità dei dati;
* la dimensione dell'effetto accompagna sempre il P;
* un risultato non significativo non è letto come «nessun effetto»: si dice con quali effetti
  i dati restano compatibili, e se l'intervallo è largo lo si dichiara esplicitamente.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats

import stats_core as sc
from i18n import t

ALPHA = sc.ALPHA
WIDE_REL = 0.20      # intervallo che arriva al 20% del valore di riferimento: «largo»
NARROW_REL = 0.10    # entro il 10%: «stretto»
COHEN_NOTE = ("Le etichette piccolo, medio e grande seguono le soglie convenzionali di Cohen: sono indicative, "
              "conta di più che cosa significa la differenza dal punto di vista biologico.")


def cohen_note():
    return t(COHEN_NOTE)


# ------------------------------------------------------------------ dimensioni dell'effetto

def magnitude(value, kind):
    v = abs(value)
    thr = {"d": (0.2, 0.5, 0.8), "r": (0.1, 0.3, 0.5), "eta": (0.01, 0.06, 0.14)}[kind]
    if not np.isfinite(v):
        return t("non calcolabile")
    if v < thr[0]:
        return t("trascurabile")
    if v < thr[1]:
        return t("piccolo")
    if v < thr[2]:
        return t("medio")
    return t("grande")


def hedges_g(a, b):
    """Differenza standardizzata (a − b) con correzione per piccoli campioni e IC 95% approssimato."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n1, n2 = len(a), len(b)
    sp = math.sqrt(((n1 - 1) * a.var(ddof=1) + (n2 - 1) * b.var(ddof=1)) / (n1 + n2 - 2))
    if sp == 0:
        return np.nan, np.nan, np.nan
    j = 1 - 3 / (4 * (n1 + n2) - 9)
    g = (a.mean() - b.mean()) / sp * j
    se = math.sqrt((n1 + n2) / (n1 * n2) + g ** 2 / (2 * (n1 + n2)))
    return g, g - 1.96 * se, g + 1.96 * se


def cohen_dz(diffs):
    d = np.asarray(diffs, float)
    n = len(d)
    sd = d.std(ddof=1)
    if sd == 0 or n < 2:
        return np.nan, np.nan, np.nan
    dz = d.mean() / sd
    se = math.sqrt(1 / n + dz ** 2 / (2 * n))
    return dz, dz - 1.96 * se, dz + 1.96 * se


def rank_biserial(a, b):
    """Correlazione rank-biserial: positiva se i valori di a tendono a essere più alti di quelli di b."""
    u = stats.mannwhitneyu(a, b, alternative="two-sided").statistic
    return 2 * u / (len(a) * len(b)) - 1


def rank_biserial_paired(diffs):
    d = np.asarray(diffs, float)
    d = d[d != 0]
    if not len(d):
        return 0.0
    r = stats.rankdata(np.abs(d))
    tp, tm = r[d > 0].sum(), r[d < 0].sum()
    return (tp - tm) / (tp + tm)


def diff_ci(b, a, welch=False):
    """IC 95% di media(b) − media(a), come nel test t di Student o di Welch."""
    n1, n2 = len(a), len(b)
    v1, v2 = np.var(a, ddof=1), np.var(b, ddof=1)
    if welch:
        se = math.sqrt(v1 / n1 + v2 / n2)
        df = (v1 / n1 + v2 / n2) ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))
    else:
        sp2 = ((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2)
        se = math.sqrt(sp2 * (1 / n1 + 1 / n2))
        df = n1 + n2 - 2
    d = np.mean(b) - np.mean(a)
    tc = stats.t.ppf(0.975, df)
    return d - tc * se, d + tc * se


# ------------------------------------------------------------------ frasi

class Units:
    """Come esprimere le differenze a seconda della trasformazione dei dati."""

    def __init__(self, mode="Nessuna"):
        self.mode = mode

    @property
    def pct(self):
        return self.mode == "Percentuale del controllo"

    @property
    def log2(self):
        return self.mode == "log2 fold change rispetto al controllo"

    def amount(self, x):
        if self.pct:
            return t("{x} punti percentuali", x=sc.fmt(abs(x)))
        if self.log2:
            return t("{x} in log₂ (cioè un fattore {f})", x=sc.fmt(abs(x)), f=sc.fmt(2 ** abs(x)))
        return sc.fmt(abs(x))

    def signed(self, x):
        return ("+" if x > 0 else "−") + self.amount(x) if x != 0 else "0"


def _rel(x, ref, units):
    """Quota della differenza rispetto al valore di riferimento (None se non sensato)."""
    if units.pct:
        return abs(x) / 100
    if units.log2 or ref is None or not np.isfinite(ref) or ref == 0:
        return None
    return abs(x) / abs(ref)


def compare(g1, g2, diff, lo, hi, p, ref=None, units=None, effect=None, adjusted=False, median=False):
    """Frase per un confronto g1 vs g2, con diff = media(g1) − media(g2) (o differenza delle mediane)."""
    units = units or Units()
    p_txt = sc.p_phrase(p, adjusted=adjusted)
    amt = units.amount(diff)
    if median:
        head = (t("**{g1} vs {g2}**: {g1} ha la mediana più alta di {amt}", g1=g1, g2=g2, amt=amt) if diff > 0 else
                t("**{g1} vs {g2}**: {g1} ha la mediana più bassa di {amt}", g1=g1, g2=g2, amt=amt))
    else:
        head = (t("**{g1} vs {g2}**: {g1} è più alto di {amt}", g1=g1, g2=g2, amt=amt) if diff > 0 else
                t("**{g1} vs {g2}**: {g1} è più basso di {amt}", g1=g1, g2=g2, amt=amt))
    has_ci = lo is not None and hi is not None and np.isfinite(lo) and np.isfinite(hi)
    if has_ci:
        head += t(" (IC 95% da {lo} a {hi}; {p}).", lo=sc.fmt(lo), hi=sc.fmt(hi), p=p_txt)
    else:
        head += f" ({p_txt})."
    parts = [head]
    if effect is not None and np.isfinite(effect[1]):
        name, val, elo, ehi, kind = effect
        if elo is not None and np.isfinite(elo):
            e = t("Dimensione dell'effetto: {name} = {val} ({mag}), IC 95% da {lo} a {hi}.", name=t(name),
                  val=sc.fmt(val), mag=magnitude(val, kind), lo=sc.fmt(elo), hi=sc.fmt(ehi))
        else:
            e = t("Dimensione dell'effetto: {name} = {val} ({mag}).", name=t(name), val=sc.fmt(val),
                  mag=magnitude(val, kind))
        parts.append(e)
    if not has_ci:
        if p >= ALPHA:
            parts.append(t("La differenza non è statisticamente significativa, ma questo non dimostra che non ci "
                           "sia un effetto; per questo test l'intervallo di confidenza non è disponibile, quindi "
                           "guarda la dimensione dell'effetto."))
        return " ".join(parts)
    near, far = sorted((abs(lo), abs(hi)))
    if p < ALPHA and lo * hi > 0:
        parts.append(t("L'intervallo non comprende lo zero: la differenza reale è plausibilmente tra "
                       "{near} e {far}.", near=units.amount(near), far=units.amount(far)))
        rn = _rel(near, ref, units)
        if rn is not None and rn < NARROW_REL / 2:
            parts.append(t("Il limite più vicino allo zero è piccolo: l'effetto potrebbe anche essere modesto."))
    elif p >= ALPHA:
        if lo < 0 < hi:
            parts.append(t("La differenza non è statisticamente significativa, ma **questo non vuol dire che non ci "
                           "sia differenza**: i dati sono compatibili con qualunque valore da una diminuzione di "
                           "{lo} a un aumento di {hi} di {g1} rispetto a {g2}, cioè con nessuna differenza ma anche "
                           "con una differenza fino a {far}.", lo=units.amount(lo), hi=units.amount(hi), g1=g1,
                           g2=g2, far=units.amount(far)))
        else:
            parts.append(t("La differenza non è statisticamente significativa, ma **questo non vuol dire che non ci "
                           "sia differenza**: i dati sono compatibili con qualunque valore da {lo} a {hi}, cioè "
                           "con nessuna differenza ma anche con una differenza fino a {far}.", lo=sc.fmt(lo),
                           hi=sc.fmt(hi), far=units.amount(far)))
        rf = _rel(far, ref, units)
        wide_std = effect is not None and effect[3] is not None and np.isfinite(effect[3]) and \
            max(abs(effect[2]), abs(effect[3])) >= 0.8 and effect[4] == "d"
        if (rf is not None and rf >= WIDE_REL) or (rf is None and wide_std):
            if rf is not None and not units.pct:
                parts.append(t("⚠️ L'intervallo è largo (fino a circa {q}% del valore di {g2}): con questi dati "
                               "non si può escludere un effetto anche importante. Per concludere servirebbero più "
                               "repliche indipendenti.", q=sc.fmt(rf * 100, 2), g2=g2))
            else:
                parts.append(t("⚠️ L'intervallo è largo: con questi dati non si può escludere un effetto anche "
                               "importante. Per concludere servirebbero più repliche indipendenti."))
        elif rf is not None and rf < NARROW_REL:
            parts.append(t("L'intervallo è stretto: se una differenza esiste, è probabilmente piccola "
                           "(al massimo circa {q}% del valore di {g2}).", q=sc.fmt(rf * 100, 2), g2=g2))
    return " ".join(parts)


def compare_np(g1, g2, x1, x2, p, paired=False, units=None, adjusted=False):
    """Frase per un confronto non parametrico g1 vs g2 (x1, x2: valori dei due gruppi, appaiati se paired).

    Dati appaiati: si descrivono le differenze soggetto per soggetto (mediana delle differenze e quante coppie
    vanno in ciascuna direzione), coerenti con l'r rank-biserial per dati appaiati.
    Dati indipendenti: differenza tra le mediane e r rank-biserial espresso anche come probabilità che un valore
    di g1 superi uno di g2."""
    units = units or Units()
    p_txt = sc.p_phrase(p, adjusted=adjusted)
    x1, x2 = np.asarray(x1, float), np.asarray(x2, float)
    parts = []
    if paired:
        d = x1 - x2
        d = d[np.isfinite(d)]
        md = float(np.median(d))
        pos, neg, zero = int((d > 0).sum()), int((d < 0).sum()), int((d == 0).sum())
        common = dict(g1=g1, g2=g2, md=units.signed(md) if md else "0", pos=pos, neg=neg, n=len(d), p=p_txt)
        if zero:
            parts.append(t("**{g1} vs {g2}**: la mediana delle differenze appaiate ({g1} − {g2}) è {md}; {g1} è "
                           "più alto in {pos} coppie su {n}, più basso in {neg} e uguale in {zero} ({p}).",
                           zero=zero, **common))
        else:
            parts.append(t("**{g1} vs {g2}**: la mediana delle differenze appaiate ({g1} − {g2}) è {md}; {g1} è "
                           "più alto in {pos} coppie su {n} e più basso in {neg} ({p}).", **common))
        r = rank_biserial_paired(d)
        parts.append(t("Dimensione dell'effetto: {name} = {val} ({mag}).", name=t("r rank-biserial"),
                       val=sc.fmt(r), mag=magnitude(r, "r")))
        if md and r and np.sign(md) != np.sign(r):
            parts.append(t("La mediana delle differenze e l'r vanno in direzioni opposte: l'r pesa anche quanto "
                           "sono grandi le differenze, la mediana no. Le differenze sono piccole e senza una "
                           "direzione netta."))
    else:
        dm = float(np.median(x1) - np.median(x2))
        amt = units.amount(dm)
        parts.append(t("**{g1} vs {g2}**: {g1} ha la mediana più alta di {amt}", g1=g1, g2=g2, amt=amt) if dm > 0
                     else t("**{g1} vs {g2}**: {g1} ha la mediana più bassa di {amt}", g1=g1, g2=g2, amt=amt)
                     if dm < 0 else t("**{g1} vs {g2}**: le mediane sono uguali", g1=g1, g2=g2))
        parts[-1] += f" ({p_txt})."
        r = rank_biserial(x1, x2)
        parts.append(t("Dimensione dell'effetto: r rank-biserial = {val} ({mag}): un valore di {g1} supera uno "
                       "di {g2} nel {pct}% dei confronti (i pari contano la metà).", val=sc.fmt(r),
                       mag=magnitude(r, "r"), g1=g1, g2=g2, pct=sc.fmt((r + 1) / 2 * 100, 3)))
        if dm and r and np.sign(dm) != np.sign(r):
            parts.append(t("La differenza tra le mediane e l'r vanno in direzioni opposte: le due distribuzioni "
                           "sono molto simili e la differenza non ha una direzione chiara."))
    if p >= ALPHA:
        parts.append(t("La differenza non è statisticamente significativa, ma questo non dimostra che non ci "
                       "sia un effetto; per questo test l'intervallo di confidenza non è disponibile, quindi "
                       "guarda la dimensione dell'effetto."))
    return " ".join(parts)


# ------------------------------------------------------------------ sezione Colonne (e SuperPlot)

def columns(result, groups, design="Gruppi indipendenti", parametric=True, paired_m=None, nmode="Nessuna",
            mu=None):
    units = Units(nmode)
    names = list(groups)
    out = []
    title = result.title
    if design.startswith("Confronto con") and result.posthoc is not None:
        df = result.posthoc
        dcol = [c for c in df.columns if c.startswith("Differenza")][0]
        for _, r in df.iterrows():
            v = groups[r.Gruppo]
            eff = None
            if parametric and len(v) > 1 and np.std(v, ddof=1) > 0:
                dz = cohen_dz(np.asarray(v, float) - mu)
                eff = ("d", dz[0], dz[1], dz[2], "d")
            out.append(compare(r.Gruppo, t("il valore teorico {mu}", mu=sc.fmt(mu)), r[dcol], r["IC 95% inf"],
                               r["IC 95% sup"], r["P corretto"], ref=mu if mu else None, units=units, effect=eff,
                               adjusted=len(df) > 1))
        return out + [cohen_note()]
    if len(names) == 2:
        (n1, a), (n2, b) = groups.items()
        a, b = np.asarray(a, float), np.asarray(b, float)
        if paired_m is not None:
            a, b = paired_m[n1].to_numpy(float), paired_m[n2].to_numpy(float)
            d = b - a
            if parametric:
                se = d.std(ddof=1) / math.sqrt(len(d))
                tc = stats.t.ppf(0.975, len(d) - 1)
                dz = cohen_dz(d)
                out.append(compare(n2, n1, d.mean(), d.mean() - tc * se, d.mean() + tc * se, result.p, ref=a.mean(),
                                   units=units, effect=("d_z", dz[0], dz[1], dz[2], "d")))
            else:
                out.append(compare_np(n2, n1, b, a, result.p, paired=True, units=units))
        elif parametric:
            lo, hi = diff_ci(b, a, welch="Welch" in title)
            g = hedges_g(b, a)
            out.append(compare(n2, n1, b.mean() - a.mean(), lo, hi, result.p, ref=a.mean(), units=units,
                               effect=("g di Hedges", g[0], g[1], g[2], "d")))
        else:
            out.append(compare_np(n2, n1, b, a, result.p, units=units))
        return out + [cohen_note()]
    # tre o più gruppi
    data = [np.asarray(groups[n], float) for n in names]
    allv = np.concatenate(data)
    ss_t = ((allv - allv.mean()) ** 2).sum()
    if parametric and paired_m is None and ss_t > 0:
        ss_b = sum(len(d) * (d.mean() - allv.mean()) ** 2 for d in data)
        eta = ss_b / ss_t
        out.append(t("Nel complesso, le differenze tra i gruppi spiegano una quota pari a {pct}% della variabilità totale "
                     "(η² = {eta}, effetto {mag}); {p}.", pct=sc.fmt(eta * 100, 2), eta=sc.fmt(eta),
                     mag=magnitude(eta, 'eta'), p=sc.p_phrase(result.p)))
    elif paired_m is not None and parametric:
        out.append(t("Effetto complessivo delle condizioni: {p}.", p=sc.p_phrase(result.p)))
    if result.posthoc is None:
        out.append(t("Non hai scelto confronti multipli: il test globale dice se almeno un gruppo differisce, "
                     "ma non quale."))
        return out
    ph = result.posthoc
    means = {n: float(np.mean(groups[n])) for n in names}
    has_ci = "IC 95% inf" in ph.columns
    rows = sorted(ph.iterrows(), key=lambda x: x[1]["P corretto"])
    order = {n: i for i, n in enumerate(names)}
    for _, r in rows[:12]:
        g1, g2 = r.G1, r.G2
        flip = order.get(g1, 0) < order.get(g2, 0)   # il gruppo più a sinistra (es. il controllo) fa da riferimento
        if flip:
            g1, g2 = g2, g1
        if has_ci:
            dif = -r.Differenza if flip else r.Differenza
            lo_, hi_ = (-r["IC 95% sup"], -r["IC 95% inf"]) if flip else (r["IC 95% inf"], r["IC 95% sup"])
            eff = None
            if parametric and paired_m is None:
                g = hedges_g(groups[g1], groups[g2])
                eff = ("g di Hedges", g[0], g[1], g[2], "d")
            elif parametric and paired_m is not None:
                dz = cohen_dz(paired_m[g1].to_numpy(float) - paired_m[g2].to_numpy(float))
                eff = ("d_z", dz[0], dz[1], dz[2], "d")
            out.append(compare(g1, g2, dif, lo_, hi_, r["P corretto"], ref=means[g2], units=units, effect=eff,
                               adjusted=True))
        else:
            if paired_m is None:
                out.append(compare_np(g1, g2, groups[g1], groups[g2], r["P corretto"], units=units, adjusted=True))
            else:
                out.append(compare_np(g1, g2, paired_m[g1].to_numpy(float), paired_m[g2].to_numpy(float),
                                      r["P corretto"], paired=True, units=units, adjusted=True))
    if not has_ci:
        out.append(t("I P dei confronti vengono dal test di Dunn, che usa i ranghi di Friedman calcolati su tutte le "
                     "condizioni insieme; l'r guarda solo le due condizioni del confronto. Per questo un r grande "
                     "può avere un P più alto di un r più piccolo.") if paired_m is not None else
                   t("I P dei confronti vengono dal test di Dunn, che usa i ranghi calcolati su tutti i gruppi "
                     "insieme; l'r guarda solo i due gruppi del confronto. Per questo un r grande può avere un P "
                     "più alto di un r più piccolo."))
    if len(rows) > 12:
        out.append(t("(Mostrati i 12 confronti con P più basso su {n}: gli altri sono nella tabella.)", n=len(rows)))
    return out + [cohen_note()]


def superplot(result, nmode="Nessuna"):
    s = result.summary
    groups = {str(c): s[s.C == c].Riepilogo.to_numpy(float) for c in s.C.cat.categories}
    pm = None
    if result.paired:
        pm = s.assign(C=s.C.astype(str), R=s.R.astype(str)).pivot(index="R", columns="C", values="Riepilogo")
        pm = pm[list(groups)].dropna()
    out = columns(result, groups, "Dati appaiati" if result.paired else "Gruppi indipendenti", True, pm, nmode)
    vc = result.vc
    if np.isfinite(vc.get("icc", np.nan)):
        out.insert(0, t("Una quota pari a {pct}% della variabilità tra cellule (all'interno di una stessa condizione) è dovuta a "
                        "differenze tra repliche biologiche: per questo le cellule non sono misure indipendenti, e "
                        "le {n} cellule valgono quanto circa {neff} misure indipendenti.",
                        pct=sc.fmt(vc['icc'] * 100, 2), n=vc['n_cells'], neff=sc.fmt(vc['n_eff'])))
    return out


# ------------------------------------------------------------------ ANOVA a due vie

def _cell_effect(data, c1, c2):
    """Dimensione dell'effetto per il confronto tra due celle: d_z se sono gli stessi soggetti (misure
    ripetute), altrimenti g di Hedges."""
    if data is None:
        return None
    m1 = (data.A == str(c1[0])) & (data.B == str(c1[1]))
    m2 = (data.A == str(c2[0])) & (data.B == str(c2[1]))
    if "S" in data.columns:
        s1 = data[m1].set_index("S").Y
        s2 = data[m2].set_index("S").Y
        common = s1.index.intersection(s2.index)
        if len(common) >= 2 and len(common) == len(s1) == len(s2):
            dz = cohen_dz(s1[common].to_numpy(float) - s2[common].to_numpy(float))
            return ("d_z", dz[0], dz[1], dz[2], "d")
    x1, x2 = data[m1].Y.to_numpy(float), data[m2].Y.to_numpy(float)
    x1, x2 = x1[np.isfinite(x1)], x2[np.isfinite(x2)]
    if len(x1) < 2 or len(x2) < 2:
        return None
    g = hedges_g(x1, x2)
    return ("g di Hedges", g[0], g[1], g[2], "d")


def twoway(result, nmode="Nessuna", col_a="A", col_b="B", data=None):
    """data: dati per cella con colonne A, B, Y (e S per le misure ripetute), per la dimensione dell'effetto."""
    units = Units(nmode)
    out = []
    tab = result.extra["Tabella ANOVA"]
    for _, rw in tab[tab.F.notna()].iterrows():
        dfe = rw["DF errore"] if "DF errore" in tab.columns and np.isfinite(rw.get("DF errore", np.nan)) else None
        if dfe is None:
            dfe = float(tab[tab.Sorgente == "Residui"].DF.iloc[0])
        pe = rw.F * rw.DF / (rw.F * rw.DF + dfe)
        msg = ("**{src}**: significativo ({p}), η² parziale = {eta} (effetto {mag})." if rw.P < ALPHA else
               "**{src}**: non significativo ({p}), η² parziale = {eta} (effetto {mag}).")
        out.append(t(msg, src=sc.source_label(rw.Sorgente), p=sc.p_phrase(rw.P), eta=sc.fmt(pe),
                     mag=magnitude(pe, 'eta')))
    inter = tab[tab.Sorgente.str.startswith("Interazione")]
    if len(inter) and inter.P.iloc[0] < ALPHA:
        out.append(t("Poiché l'interazione è significativa, l'effetto di un fattore cambia a seconda del livello "
                     "dell'altro: gli effetti principali da soli possono essere fuorvianti, guarda i confronti "
                     "livello per livello."))
    elif len(inter):
        out.append(t("L'interazione non è significativa, ma questo non dimostra che i due fattori agiscano in modo "
                     "indipendente: con pochi soggetti, il test dell'interazione ha poca potenza."))
    if result.posthoc is not None and result.comparisons:
        cell = result.extra["Medie per cella"]
        means = {(str(r[col_a]), str(r[col_b])): r.Media for _, r in cell.iterrows()}
        for (c1, c2, p), (_, r) in list(zip(result.comparisons, result.posthoc.iterrows()))[:12]:
            lab1, lab2 = " / ".join(c1), " / ".join(c2)
            out.append(compare(lab1, lab2, r.Differenza, r["IC 95% inf"], r["IC 95% sup"], r["P corretto"],
                               ref=means.get(tuple(c2)), units=units, adjusted=True,
                               effect=_cell_effect(data, c1, c2)))
    if data is not None and result.posthoc is not None and result.comparisons:
        out.append(cohen_note())
    return out


# ------------------------------------------------------------------ correlazione, curve, sopravvivenza

def correlation(result):
    f = result.fit
    x, y = f["x"], f["y"]
    pr = stats.pearsonr(x, y)
    r = float(pr.statistic)
    n = len(x)
    lo, hi = (np.tanh(np.arctanh(r) + s * 1.96 / math.sqrt(n - 3)) for s in (-1, 1)) if n > 3 else (np.nan, np.nan)
    rho = float(stats.spearmanr(x, y).statistic)
    msg = ("**r di Pearson = {r}** (IC 95% da {lo} a {hi}; {p}): correlazione positiva di entità {mag}. "
           "La retta spiega una quota pari a {pct}% della variabilità di Y." if r > 0 else
           "**r di Pearson = {r}** (IC 95% da {lo} a {hi}; {p}): correlazione negativa di entità {mag}. "
           "La retta spiega una quota pari a {pct}% della variabilità di Y.")
    out = [t(msg, r=sc.fmt(r), lo=sc.fmt(lo), hi=sc.fmt(hi), p=sc.p_phrase(pr.pvalue), mag=magnitude(r, 'r'),
             pct=sc.fmt(r * r * 100, 2))]
    if pr.pvalue >= ALPHA and np.isfinite(lo):
        msg = ("Non è significativa, ma **non dimostra l'assenza di relazione**: i dati sono compatibili con "
               "correlazioni da {lo} a {hi}, quindi anche con una relazione forte."
               if max(abs(lo), abs(hi)) >= 0.5 else
               "Non è significativa, ma **non dimostra l'assenza di relazione**: i dati sono compatibili con "
               "correlazioni da {lo} a {hi}.")
        out.append(t(msg, lo=sc.fmt(lo), hi=sc.fmt(hi)))
    elif np.isfinite(lo):
        msg = ("L'intervallo è compreso tra {lo} e {hi}: la relazione potrebbe anche essere debole."
               if min(abs(lo), abs(hi)) < 0.3 else
               "L'intervallo è compreso tra {lo} e {hi}: la relazione è almeno moderata.")
        out.append(t(msg, lo=sc.fmt(lo), hi=sc.fmt(hi)))
    if abs(r - rho) > 0.2:
        out.append(t("Pearson ({r}) e Spearman ({rho}) differiscono parecchio: la relazione potrebbe non essere "
                     "lineare, oppure pochi valori anomali stanno influenzando il risultato. Guarda il grafico.",
                     r=sc.fmt(r), rho=sc.fmt(rho)))
    out.append(t("Una correlazione, anche forte, non indica un rapporto di causa ed effetto."))
    return out


def curve_fit(fits, comparison=None, xlog=False):
    out = []
    for name, f in fits.items():
        tab = f.table.set_index("Parametro")
        ec = [i for i in tab.index if i.startswith("EC50")]
        if ec:
            v, lo, hi = tab.loc[ec[0], ["Valore", "IC 95% inf", "IC 95% sup"]]
            if np.isfinite(lo) and lo > 0:
                ratio = hi / lo
                prec = (t("stima precisa") if ratio < 3 else t("stima moderatamente precisa") if ratio < 10 else
                        t("stima poco precisa: mancano probabilmente punti attorno al valore centrale o i plateau"))
                out.append(t("**{name}**: EC50/IC50 = {v} (IC 95% da {lo} a {hi}, un intervallo di {ratio} volte): "
                             "{prec}.", name=name, v=sc.fmt(v), lo=sc.fmt(lo), hi=sc.fmt(hi), ratio=sc.fmt(ratio),
                             prec=prec))
            else:
                out.append(t("**{name}**: EC50/IC50 = {v}, ma l'intervallo di confidenza non è stimabile: il valore "
                             "va considerato molto incerto.", name=name, v=sc.fmt(v)))
        elif "Pendenza" in tab.index:
            v, lo, hi = tab.loc["Pendenza", ["Valore", "IC 95% inf", "IC 95% sup"]]
            inc = lo < 0 < hi
            msg = ("**{name}**: pendenza = {v} (IC 95% da {lo} a {hi}); l'intervallo comprende lo zero, quindi i "
                   "dati sono compatibili anche con nessuna relazione lineare." if inc else
                   "**{name}**: pendenza = {v} (IC 95% da {lo} a {hi}); l'intervallo non comprende lo zero.")
            out.append(t(msg, name=name, v=sc.fmt(v), lo=sc.fmt(lo), hi=sc.fmt(hi)))
        r2 = f.r2
        if np.isfinite(r2) and r2 < 0.8:
            out.append(t("Per {name} R² = {r2}: il modello lascia molta variabilità non spiegata; controlla che "
                         "sia il modello adatto ai dati.", name=name, r2=sc.fmt(r2)))
    if comparison is not None:
        p = comparison["P"]
        msg = ("Le curve differiscono: un'unica curva non descrive bene tutti i dataset ({p})." if p < ALPHA else
               "Il test non rileva differenze tra le curve, il che non dimostra che siano uguali: confronta gli "
               "intervalli di confidenza dei parametri ({p}).")
        out.append(t(msg, p=sc.p_phrase(p)))
    return out


def survival(result, curves):
    out = []
    if getattr(result, "hr", None):
        hr, lo, hi, g1, g2 = result.hr
        def pct(x):
            v = abs(x) * 100
            return str(int(round(v))) if v >= 1 else sc.fmt(v, 2)
        if hr < 0.995:
            head = t("**Hazard ratio {g1} / {g2} = {hr}** (IC 95% da {lo} a {hi}): il rischio stimato dell'evento in "
                     "{g1} è ridotto di circa {pct}% rispetto a {g2}, in ogni momento dell'osservazione.", g1=g1,
                     g2=g2, hr=sc.fmt(hr), lo=sc.fmt(lo), hi=sc.fmt(hi), pct=pct(1 - hr))
        elif hr > 1.005:
            head = (t("**Hazard ratio {g1} / {g2} = {hr}** (IC 95% da {lo} a {hi}): il rischio stimato dell'evento "
                      "in {g1} è aumentato di circa {pct}% rispetto a {g2}, in ogni momento dell'osservazione.", g1=g1,
                      g2=g2, hr=sc.fmt(hr), lo=sc.fmt(lo), hi=sc.fmt(hi), pct=pct(hr - 1)) if hr < 2 else
                    t("**Hazard ratio {g1} / {g2} = {hr}** (IC 95% da {lo} a {hi}): il rischio stimato dell'evento "
                      "in {g1} è circa {hr} volte quello in {g2}, in ogni momento dell'osservazione.", g1=g1, g2=g2,
                      hr=sc.fmt(hr), lo=sc.fmt(lo), hi=sc.fmt(hi)))
        else:
            head = t("**Hazard ratio {g1} / {g2} = {hr}** (IC 95% da {lo} a {hi}): il rischio stimato dell'evento è "
                     "praticamente uguale nei due gruppi.", g1=g1, g2=g2, hr=sc.fmt(hr), lo=sc.fmt(lo), hi=sc.fmt(hi))
        out.append(head)
        if lo <= 1 <= hi:
            low = t("una riduzione del rischio fino a {x}%", x=pct(1 - lo))
            high = (t("un aumento del rischio fino a {x}%", x=pct(hi - 1)) if hi < 2 else
                    t("un rischio fino a {x} volte quello in {g2}", x=sc.fmt(hi, 3), g2=g2))
            msg = ("L'intervallo comprende 1: i dati sono compatibili con nessuna differenza di rischio, ma anche con "
                   "{low} oppure con {high}. È un intervallo largo, che non permette di escludere un effetto "
                   "importante." if (lo < 0.67 or hi > 1.5) else
                   "L'intervallo comprende 1: i dati sono compatibili con nessuna differenza di rischio, ma anche con "
                   "{low} oppure con {high}. È un intervallo relativamente stretto: un effetto grande, in un "
                   "senso o nell'altro, è poco plausibile.")
            out.append(t(msg, low=low, high=high))
        elif hi < 1:
            out.append(t("L'intervallo non comprende 1: la riduzione del rischio è plausibilmente tra {a}% e "
                         "{b}%.", a=pct(1 - hi), b=pct(1 - lo)))
        elif hi < 2:
            out.append(t("L'intervallo non comprende 1: l'aumento del rischio è plausibilmente tra {a}% e "
                         "{b}%.", a=pct(lo - 1), b=pct(hi - 1)))
        else:
            out.append(t("L'intervallo non comprende 1: il rischio in {g1} è plausibilmente tra {lo} e {hi} volte "
                         "quello in {g2}.", g1=g1, g2=g2, lo=sc.fmt(lo), hi=sc.fmt(hi)))
    for name, c in curves.items():
        if not np.isfinite(c["median"]):
            out.append(t("In {name} la mediana di sopravvivenza non è raggiunta: più della metà dei soggetti non "
                         "ha avuto l'evento alla fine dell'osservazione.", name=name))
    if result.p is not None:
        out.append(t("Il log-rank pesa allo stesso modo tutto il periodo di osservazione; se le curve si "
                     "incrociano, il test può non vedere differenze reali in una parte del tempo."))
    return out
