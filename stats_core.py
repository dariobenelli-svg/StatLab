"""
StatLab, motore statistico.

Funzioni pure (nessuna dipendenza da Streamlit) così da poterle validare con i test.
Convenzione: nei confronti multipli "G1 vs G2" la differenza riportata è media(G1) − media(G2).
"""
from __future__ import annotations

import itertools
import math
import re
import warnings
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd
from scipy import optimize, stats
from statsmodels.stats.multitest import multipletests

from i18n import add_patterns, t as tr, tx

ALPHA = 0.05


# =============================================================== utilità

def stars(p) -> str:
    if p is None or not np.isfinite(p):
        return ""
    if p < 1e-4:
        return "****"
    if p < 1e-3:
        return "***"
    if p < 1e-2:
        return "**"
    if p < ALPHA:
        return "*"
    return "ns"


def fmt_p(p) -> str:
    if p is None or not np.isfinite(p):
        return "n.d."
    if p < 1e-4:
        return "< 0.0001"
    if p > 0.9999:
        return "> 0.9999"
    return f"{p:.4f}"


def p_phrase(p, adjusted=False) -> str:
    s = fmt_p(p)
    out = f"P {s}" if s.startswith(("<", ">")) else f"P = {s}"
    return tr("{p} corretto per i confronti multipli", p=out) if adjusted else out


# etichette di tabella che contengono nomi di gruppi o fattori: restano in italiano nei dati e vengono
# tradotte solo quando sono mostrate
LABEL_PATTERNS = ["Media {n}", "Mediana {n}", "Differenza ({b} − {a})", "Media delle differenze ({b} − {a})",
                  "Somma dei ranghi {n}", "Differenza tra mediane ({b} − {a})", "Mediana delle differenze ({b} − {a})",
                  "Rango medio {n}", "Hazard ratio log-rank ({a} / {b})", "Rapporto tra mediane ({a} / {b})",
                  "{a} (tra soggetti)", "{b} (ripetuto)", "Residui per {n}", "Soggetti entro {a} (errore)",
                  "{v} (una coda)", "{v} (IC 95% {lo} ; {hi})"]
add_patterns(LABEL_PATTERNS)


def source_label(s):
    """Nome di una sorgente di variabilità (o di un'etichetta di tabella) nella lingua scelta."""
    return tx(s)


def fmt(x, digits: int = 4) -> str:
    try:
        xf = float(x)
    except (TypeError, ValueError):
        return str(x)
    if not np.isfinite(xf):
        return "n.d."
    if xf == 0:
        return "0"
    a = abs(xf)
    if a >= 1e5 or a < 1e-3:
        return f"{xf:.{digits - 1}e}"
    decimals = max(0, digits - 1 - int(math.floor(math.log10(a))))
    return f"{xf:.{decimals}f}"


# --------------------------------------------------------------- lettura dei numeri scritti dall'utente
#
# Ogni cella viene letta con regole esplicite; quello che non è un numero non viene indovinato ma
# segnalato (parse_numbers restituisce l'elenco dei problemi), così l'interfaccia può dirlo all'utente
# invece di scartare la cella in silenzio.

MISSING_MARKS = {"na", "n/a", "n.a.", "nan", "null", "none", "-", "–", "—", "n.d.", "n.d", "nd", "#n/a", "?"}
_NUM_PLAIN = re.compile(r"^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?$")
_AMBIGUOUS = re.compile(r"^[+-]?[1-9]\d{0,2}([.,])\d{3}$")      # 1,234 o 1.234: decimali o migliaia?
_IT_GROUPED = re.compile(r"^[+-]?\d{1,3}(?:\.\d{3})+(?:,\d+)?$")  # 1.234,5  1.234.567
_EN_GROUPED = re.compile(r"^[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?$")  # 1,234.5  1,234,567
_SP_GROUPED = re.compile(r"^[+-]?\d{1,3}(?: \d{3})+(?:[.,]\d+)?$")  # 1 234,5
_SPACES = re.compile(r"[    ]")


@dataclass
class InputIssue:
    row: int          # posizione nella colonna, da 0
    text: str         # contenuto originale della cella
    kind: str         # missing, censored, excel, percent, text, ambiguous
    value: float = float("nan")      # per «ambiguous»: il valore letto (decimale)
    alt: float = float("nan")        # per «ambiguous»: la lettura alternativa (migliaia)


def _parse_cell(raw) -> tuple[float, str | None, str | None]:
    """(valore, tipo di problema o None, separatore decimale usato o None)."""
    if raw is None or (not isinstance(raw, str) and pd.isna(raw)):
        return np.nan, None, None
    if isinstance(raw, (bool, np.bool_)):
        return float(raw), None, None
    if isinstance(raw, (int, float, np.integer, np.floating)):
        return float(raw), None, None
    x = _SPACES.sub(" ", str(raw)).strip().replace("−", "-")
    if not x:
        return np.nan, None, None
    if x.lower() in MISSING_MARKS:
        return np.nan, "missing", None
    if _NUM_PLAIN.match(x):
        sep = "," if "," in x else ("." if "." in x else None)
        return float(x.replace(",", ".")), None, sep
    if _IT_GROUPED.match(x):
        return float(x.replace(".", "").replace(",", ".")), None, ","
    if _EN_GROUPED.match(x):
        return float(x.replace(",", "")), None, "."
    if _SP_GROUPED.match(x):
        return float(x.replace(" ", "").replace(",", ".")), None, None
    if x[0] in "<>≤≥":
        return np.nan, "censored", None
    if x.startswith("#"):
        return np.nan, "excel", None
    if x.endswith("%"):
        return np.nan, "percent", None
    return np.nan, "text", None


def parse_numbers(s: pd.Series) -> tuple[pd.Series, list[InputIssue]]:
    """Converte una colonna in numeri e restituisce anche le celle che non è stato possibile leggere.

    Accetta la virgola o il punto decimale, i separatori delle migliaia quando non c'è ambiguità
    (1.234,5  1,234.5  1 234) e la notazione scientifica. Le scritte di valore mancante (n.d., NA, -)
    diventano celle vuote; i valori censurati (<0,1), gli errori di Excel, le percentuali e il testo
    diventano celle vuote ma vengono segnalati. Un valore come 1,234 o 1.234 si legge come decimale; viene
    segnalato come ambiguo quando il resto della colonna rende plausibile la lettura come migliaia.
    """
    if pd.api.types.is_bool_dtype(s):
        return s.astype(float), []
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors="coerce").astype(float), []
    vals, issues, clear_seps, candidates, integers = [], [], set(), [], False
    for i, raw in enumerate(s.tolist()):
        v, kind, sep = _parse_cell(raw)
        vals.append(v)
        if kind:
            issues.append(InputIssue(i, str(raw).strip(), kind))
            continue
        text = _SPACES.sub(" ", str(raw)).strip() if isinstance(raw, str) else ""
        if sep is None:
            integers = integers or bool(re.fullmatch(r"[+-]?\d+", text))
            continue
        m = _AMBIGUOUS.match(text)
        if m and _NUM_PLAIN.match(text):
            candidates.append((i, text, v, m.group(1)))
        else:
            clear_seps.add(sep)
    # 1,234 si legge come decimale. Si segnala solo quando il resto della colonna rende plausibile la
    # lettura come migliaia: numeri interi senza separatore (987  1,234  2,345) o l'altro separatore
    # usato come decimale (0.5  1,234). Una colonna di soli valori come 1.032  2.031 resta decimale.
    for i, text, v, sep in candidates:
        other = "." if sep == "," else ","
        if sep not in clear_seps and (integers or other in clear_seps):
            issues.append(InputIssue(i, text, "ambiguous", v, float(re.sub(r"[.,]", "", text))))
    return pd.Series(vals, index=s.index, dtype=float), issues


def to_numeric(s: pd.Series) -> pd.Series:
    """Converte in numeri accettando anche la virgola decimale (Excel in italiano)."""
    return parse_numbers(s)[0]


def numeric_share(s: pd.Series) -> tuple[int, float]:
    """Numero di celle non vuote e frazione di esse leggibile come numero."""
    vals, issues = parse_numbers(s)
    bad = sum(1 for p in issues if p.kind != "ambiguous")
    n = int(vals.notna().sum()) + bad
    return n, (float(vals.notna().sum()) / n if n else 0.0)


def column_groups(df: pd.DataFrame, cols=None) -> dict[str, np.ndarray]:
    cols = list(df.columns) if cols is None else cols
    out = {}
    for c in cols:
        v = to_numeric(df[c]).to_numpy(dtype=float)
        v = v[np.isfinite(v)]
        if v.size:
            out[str(c)] = v
    return out


def paired_matrix(df: pd.DataFrame, cols) -> pd.DataFrame:
    m = pd.concat([to_numeric(df[c]) for c in cols], axis=1)
    m.columns = [str(c) for c in cols]
    return m.dropna()


def _kv(rows) -> pd.DataFrame:
    return pd.DataFrame([(str(a), str(b)) for a, b in rows], columns=["Parametro", "Valore"])


def _signif_sentence(p, what="La differenza") -> str:
    if p is None or not np.isfinite(p):
        return ""
    if p < ALPHA:
        return tr("{what} è statisticamente significativa ({p}, {stars}).", what=tr(what), p=p_phrase(p),
                 stars=stars(p))
    return tr("{what} non è statisticamente significativa ({p}, α = {alpha}).", what=tr(what), p=p_phrase(p),
             alpha=ALPHA)


@dataclass
class Result:
    title: str
    p: float | None = None
    conclusion: str = ""
    table: pd.DataFrame | None = None
    posthoc: pd.DataFrame | None = None
    extra: dict = field(default_factory=dict)
    comparisons: list = field(default_factory=list)  # (chiave1, chiave2, p)
    notes: list = field(default_factory=list)
    info: list = field(default_factory=list)
    p_label: str = "Valore di P"


# =============================================================== descrittiva

def descriptives(groups: dict[str, np.ndarray]) -> pd.DataFrame:
    rows = []
    for name, v in groups.items():
        n = len(v)
        mean = float(np.mean(v))
        sd = float(np.std(v, ddof=1)) if n > 1 else np.nan
        sem = sd / math.sqrt(n) if n > 1 else np.nan
        tc = stats.t.ppf(0.975, n - 1) if n > 1 else np.nan
        sw = np.nan
        if n >= 3 and np.ptp(v) > 0:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                sw = float(stats.shapiro(v).pvalue)
        rows.append({
            "Gruppo": name, "N": n, "Media": mean, "DS": sd, "ES (SEM)": sem,
            "IC 95% inf": mean - tc * sem, "IC 95% sup": mean + tc * sem,
            "Mediana": float(np.median(v)), "25° perc.": float(np.percentile(v, 25)),
            "75° perc.": float(np.percentile(v, 75)), "Minimo": float(np.min(v)),
            "Massimo": float(np.max(v)),
            "CV %": sd / mean * 100 if (n > 1 and mean != 0) else np.nan,
            "Shapiro-Wilk P": sw,
            "Normale?": "" if not np.isfinite(sw) else ("sì" if sw >= ALPHA else "no"),
        })
    return pd.DataFrame(rows)


def error_value(v: np.ndarray, kind: str) -> float:
    n = len(v)
    if n < 2 or kind == "Nessuna":
        return 0.0
    sd = float(np.std(v, ddof=1))
    if kind == "DS":
        return sd
    sem = sd / math.sqrt(n)
    if kind == "ES (SEM)":
        return sem
    if kind == "IC 95%":
        return stats.t.ppf(0.975, n - 1) * sem
    return 0.0


# =============================================================== due gruppi

def ttest_unpaired(n1: str, a: np.ndarray, n2: str, b: np.ndarray, welch=False) -> Result:
    k1, k2 = len(a), len(b)
    if k1 < 2 or k2 < 2:
        raise ValueError(tr("Servono almeno 2 valori per gruppo."))
    m1, m2 = a.mean(), b.mean()
    v1, v2 = a.var(ddof=1), b.var(ddof=1)
    diff = m2 - m1
    if welch:
        se = math.sqrt(v1 / k1 + v2 / k2)
        df = (v1 / k1 + v2 / k2) ** 2 / ((v1 / k1) ** 2 / (k1 - 1) + (v2 / k2) ** 2 / (k2 - 1))
    else:
        sp2 = ((k1 - 1) * v1 + (k2 - 1) * v2) / (k1 + k2 - 2)
        se = math.sqrt(sp2 * (1 / k1 + 1 / k2))
        df = k1 + k2 - 2
    t = diff / se
    p = 2 * stats.t.sf(abs(t), df)
    tc = stats.t.ppf(0.975, df)
    # F test per le varianze
    if v1 >= v2:
        F, dfn, dfd = v1 / v2 if v2 > 0 else np.inf, k1 - 1, k2 - 1
    else:
        F, dfn, dfd = v2 / v1 if v1 > 0 else np.inf, k2 - 1, k1 - 1
    pF = min(1.0, 2 * stats.f.sf(F, dfn, dfd))
    eta2 = t ** 2 / (t ** 2 + df)
    name = "Test t di Welch (varianze diverse)" if welch else "Test t di Student per dati non appaiati"
    tab = _kv([
        ("Confronto", f"{n2} vs {n1}"),
        ("t", fmt(t)), ("Gradi di libertà", fmt(df)), ("P (due code)", fmt_p(p)),
        ("Significatività", stars(p)),
        (f"Media {n1}", fmt(m1)), (f"Media {n2}", fmt(m2)),
        (f"Differenza ({n2} − {n1})", fmt(diff)),
        ("IC 95% della differenza", f"{fmt(diff - tc * se)} ; {fmt(diff + tc * se)}"),
        ("ES della differenza", fmt(se)),
        ("R² (eta²)", fmt(eta2)),
        ("Test F per le varianze", f"F = {fmt(F)}, DFn = {dfn}, DFd = {dfd}, {p_phrase(pF)}"),
    ])
    r = Result(name, p, _signif_sentence(p), tab, comparisons=[(n1, n2, p)])
    if not welch and pF < ALPHA:
        r.notes.append(tr("Le varianze differiscono in modo significativo (test F): valuta il test t di Welch."))
    return r


def ttest_paired(m: pd.DataFrame) -> Result:
    n1, n2 = m.columns[:2]
    a, b = m[n1].to_numpy(float), m[n2].to_numpy(float)
    n = len(a)
    if n < 2:
        raise ValueError(tr("Servono almeno 2 coppie complete."))
    d = b - a
    md, sd = d.mean(), d.std(ddof=1)
    se = sd / math.sqrt(n)
    t = md / se if se > 0 else np.inf
    df = n - 1
    p = 2 * stats.t.sf(abs(t), df)
    tc = stats.t.ppf(0.975, df)
    rows = [
        ("Confronto", f"{n2} vs {n1}"), ("Coppie analizzate", n),
        ("t", fmt(t)), ("Gradi di libertà", df), ("P (due code)", fmt_p(p)),
        ("Significatività", stars(p)),
        (f"Media delle differenze ({n2} − {n1})", fmt(md)),
        ("DS delle differenze", fmt(sd)),
        ("IC 95% della media delle differenze", f"{fmt(md - tc * se)} ; {fmt(md + tc * se)}"),
        ("R² (eta²)", fmt(t ** 2 / (t ** 2 + df))),
    ]
    if n > 2 and np.ptp(a) > 0 and np.ptp(b) > 0:
        r, pr = stats.pearsonr(a, b)
        rows.append(("Efficacia dell'appaiamento", f"r = {fmt(r)}, {p_phrase(pr / 2 if r > 0 else 1 - pr / 2)} (una coda)"))
    res = Result(tr("Test t per dati appaiati"), p, _signif_sentence(p), _kv(rows),
                 comparisons=[(n1, n2, p)])
    return res


# =============================================================== P esatte (campioni piccoli)

def _mw_exact_p(a, b, max_small=100, max_work=1.2e9):
    """P esatta (due code) del Mann-Whitney, valida anche con valori pari:
    distribuzione della somma dei ranghi medi per enumerazione completa.
    Come Prism, si usa finché il gruppo più piccolo ha al massimo 100 valori
    (e il calcolo resta rapido); altrimenti None e si usa l'approssimazione."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) == 0 or len(b) == 0:
        return None
    if len(a) > len(b):
        a, b = b, a
    n1, N = len(a), len(a) + len(b)
    if n1 > max_small or n1 * N * N * (N + 1) > max_work:
        return None
    r2 = np.rint(2 * stats.rankdata(np.concatenate([a, b]))).astype(int)
    S = int(r2.sum())
    dp = np.zeros((n1 + 1, S + 1))
    dp[0, 0] = 1.0
    for v in r2:
        for j in range(n1, 0, -1):
            dp[j, v:] += dp[j - 1, :S + 1 - v]
    dist = dp[n1]
    E = n1 * S / N
    w = int(r2[:n1].sum())
    p = dist[np.abs(np.arange(S + 1) - E) >= abs(w - E) - 1e-9].sum() / dist.sum()
    return float(min(1.0, p))


def _spearman_exact_p(x, y, max_n=9):
    """P esatta (due code) di Spearman su tutte le n! permutazioni."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    if n > max_n or n < 3:
        return None
    rx, ry = stats.rankdata(x), stats.rankdata(y)
    rx, ry = rx - rx.mean(), ry - ry.mean()
    if (rx ** 2).sum() == 0 or (ry ** 2).sum() == 0:
        return None
    obs = abs(float((rx * ry).sum()))
    perms = np.array(list(itertools.permutations(range(n))), dtype=np.int8)
    vals = np.abs(ry[perms] @ rx)
    return float(np.mean(vals >= obs - 1e-9 * max(1.0, obs)))


def _friedman_exact_p(Y, max_work=5_000_000):
    """P esatta del Friedman: tutte le permutazioni dei ranghi entro ciascun soggetto
    (distribuzione delle somme dei ranghi per programmazione dinamica vettorizzata).
    Restituisce None quando il calcolo sarebbe troppo pesante."""
    Y = np.asarray(Y, float)
    n, k = Y.shape
    if k > 6:
        return None
    R2 = np.rint(2 * np.apply_along_axis(stats.rankdata, 1, Y)).astype(np.int64)
    base = int(2 * n * k + 1)
    if base ** k >= 2 ** 62:
        return None
    w = base ** np.arange(k, dtype=np.int64)
    keys, cnt = np.zeros(1, np.int64), np.ones(1)
    for row in R2:
        pm = np.array(list(itertools.permutations(row)), dtype=np.int64)
        pk, pc = np.unique(pm @ w, return_counts=True)
        if len(keys) * len(pk) > max_work:
            return None
        allk = (keys[:, None] + pk[None, :]).ravel()
        allc = (cnt[:, None] * pc[None, :]).ravel()
        keys, inv = np.unique(allk, return_inverse=True)
        cnt = np.bincount(inv.ravel(), weights=allc)
    ss = np.zeros(len(keys), np.int64)
    rem = keys.copy()
    for _ in range(k):
        rem, d = np.divmod(rem, base)
        ss += d * d
    obs = int((R2.sum(0) ** 2).sum())
    return float(min(1.0, cnt[ss >= obs].sum() / cnt.sum()))


def mann_whitney(n1, a, n2, b) -> Result:
    res = stats.mannwhitneyu(a, b, alternative="two-sided", method="auto")
    U1 = float(res.statistic)
    U = min(U1, len(a) * len(b) - U1)
    pe = _mw_exact_p(a, b)
    exact = pe is not None
    p = pe if exact else float(res.pvalue)
    r = stats.rankdata(np.concatenate([a, b]))
    tab = _kv([
        ("Confronto", f"{n2} vs {n1}"),
        ("U di Mann-Whitney", fmt(U)), ("P (due code)", fmt_p(p)),
        ("Calcolo di P", "esatto" if exact else "approssimazione normale"),
        ("Significatività", stars(p)),
        (f"Somma dei ranghi {n1}", fmt(r[:len(a)].sum())),
        (f"Somma dei ranghi {n2}", fmt(r[len(a):].sum())),
        (f"Mediana {n1}", fmt(np.median(a))), (f"Mediana {n2}", fmt(np.median(b))),
        (f"Differenza tra mediane ({n2} − {n1})", fmt(np.median(b) - np.median(a))),
    ])
    return Result(tr("Test di Mann-Whitney"), p, _signif_sentence(p), tab, comparisons=[(n1, n2, p)])


def wilcoxon_paired(m: pd.DataFrame) -> Result:
    n1, n2 = m.columns[:2]
    a, b = m[n1].to_numpy(float), m[n2].to_numpy(float)
    d = b - a
    nz = d[d != 0]
    if len(nz) < 1:
        raise ValueError(tr("Tutte le differenze sono nulle."))
    rk = stats.rankdata(np.abs(nz))
    W = float(np.sum(np.sign(nz) * rk))
    res = stats.wilcoxon(b, a, zero_method="wilcox", alternative="two-sided")
    p = float(res.pvalue)
    tab = _kv([
        ("Confronto", f"{n2} vs {n1}"), ("Coppie analizzate", len(d)),
        ("W (somma dei ranghi con segno)", fmt(W)),
        ("Somma ranghi positivi", fmt(rk[nz > 0].sum())),
        ("Somma ranghi negativi", fmt(-rk[nz < 0].sum())),
        ("P (due code)", fmt_p(p)), ("Significatività", stars(p)),
        (f"Mediana delle differenze ({n2} − {n1})", fmt(np.median(d))),
    ])
    return Result(tr("Test di Wilcoxon per dati appaiati"), p, _signif_sentence(p), tab,
                  comparisons=[(n1, n2, p)])


# =============================================================== post hoc

POSTHOC_ORD = ["Tukey (tutti contro tutti)", "Dunnett (ognuno contro il controllo)",
               "Šidák (tutti contro tutti)", "Holm-Šidák (tutti contro tutti)",
               "Bonferroni (tutti contro tutti)", "Nessuno"]
POSTHOC_WELCH = ["Games-Howell (tutti contro tutti)", "Nessuno"]
POSTHOC_KW = ["Dunn (tutti contro tutti)", "Dunn (ognuno contro il controllo)", "Nessuno"]
POSTHOC_RM = ["Šidák (tutti contro tutti)", "Holm-Šidák (tutti contro tutti)",
              "Bonferroni (tutti contro tutti)", "Dunnett (ognuno contro il controllo)",
              "Šidák (ognuno contro il controllo)", "Nessuno"]


def _dunnett_paired(tvals, df, alpha=0.05, seed=12345):
    """Dunnett per confronti contro un controllo con varianze separate (t appaiati, df = n − 1), come in
    Prism: t multivariata con correlazione 0.5 tra i confronti. Restituisce P corretti e valore critico."""
    from scipy.optimize import brentq
    from scipy.stats import multivariate_t
    m = len(tvals)
    if m == 1:
        return [2 * stats.t.sf(abs(tvals[0]), df)], stats.t.ppf(1 - alpha / 2, df)
    R = np.full((m, m), 0.5)
    np.fill_diagonal(R, 1.0)
    mvt = multivariate_t(loc=np.zeros(m), shape=R, df=df, seed=seed)

    def p_of(c, pts=200000):
        return 1 - mvt.cdf(np.full(m, c), lower_limit=np.full(m, -c), maxpts=pts)
    ps = [min(1.0, max(0.0, p_of(abs(tv)))) if np.isfinite(tv) else 0.0 for tv in tvals]
    # il valore critico sta tra quello senza correzione e quello di Šidák (più conservativo)
    lo_c = stats.t.ppf(1 - alpha / 2, df)
    hi_c = stats.t.ppf(1 - (1 - (1 - alpha) ** (1 / m)) / 2, df)
    crit = brentq(lambda c: p_of(c, 40000) - alpha, lo_c, hi_c + 1e-9, xtol=1e-4)
    return ps, crit


def _ph_df(rows, statname):
    df = pd.DataFrame(rows, columns=["Confronto", "G1", "G2", "Differenza", "IC 95% inf",
                                     "IC 95% sup", statname, "P corretto"])
    df["Significatività"] = df["P corretto"].map(stars)
    df["Significativo?"] = np.where(df["P corretto"] < ALPHA, "sì", "no")
    return df


def _pairs(k, control=None):
    if control is None:
        return list(itertools.combinations(range(k), 2))
    return [(control, j) for j in range(k) if j != control]


def _adjust(pvals, method):
    m = {"bonferroni": "bonferroni", "sidak": "sidak", "holm-sidak": "holm-sidak", "holm": "holm"}[method]
    with np.errstate(divide="ignore", invalid="ignore"):
        return multipletests(np.asarray(pvals), method=m)[1]


def _ind_alpha(m, method):
    return ALPHA / m if method == "bonferroni" else 1 - (1 - ALPHA) ** (1 / m)


def posthoc_tukey(names, data):
    res = stats.tukey_hsd(*data)
    ci = res.confidence_interval(1 - ALPHA)
    ns = [len(d) for d in data]
    k = len(data)
    N = sum(ns)
    mse = sum(((d - d.mean()) ** 2).sum() for d in data) / (N - k)
    rows = []
    for i, j in _pairs(k):
        diff = data[i].mean() - data[j].mean()
        q = abs(diff) / math.sqrt(mse / 2 * (1 / ns[i] + 1 / ns[j]))
        rows.append([f"{names[i]} vs {names[j]}", names[i], names[j], diff,
                     ci.low[i, j], ci.high[i, j], q, float(res.pvalue[i, j])])
    return _ph_df(rows, "q")


def posthoc_dunnett(names, data, control):
    others = [d for i, d in enumerate(data) if i != control]
    onames = [n for i, n in enumerate(names) if i != control]
    try:
        res = stats.dunnett(*others, control=data[control], rng=np.random.default_rng(12345))
    except TypeError:
        res = stats.dunnett(*others, control=data[control], random_state=12345)
    ci = res.confidence_interval(1 - ALPHA)
    rows = []
    for j, n in enumerate(onames):
        diff = data[control].mean() - others[j].mean()
        lo, hi = -float(ci.high[j]), -float(ci.low[j])
        rows.append([f"{names[control]} vs {n}", names[control], n, diff, lo, hi,
                     float(res.statistic[j]), float(res.pvalue[j])])
    return _ph_df(rows, "t (Dunnett)")


def posthoc_pooled(names, data, method, control=None):
    """Confronti con MSE dell'ANOVA (Šidák, Holm-Šidák, Bonferroni)."""
    ns = [len(d) for d in data]
    k = len(data)
    N = sum(ns)
    dfw = N - k
    mse = sum(((d - d.mean()) ** 2).sum() for d in data) / dfw
    pairs = _pairs(k, control)
    m = len(pairs)
    raw, base = [], []
    for i, j in pairs:
        diff = data[i].mean() - data[j].mean()
        se = math.sqrt(mse * (1 / ns[i] + 1 / ns[j]))
        t = diff / se
        raw.append(2 * stats.t.sf(abs(t), dfw))
        base.append((i, j, diff, se, t))
    adj = _adjust(raw, method)
    tc = stats.t.ppf(1 - _ind_alpha(m, method) / 2, dfw)
    rows = [[f"{names[i]} vs {names[j]}", names[i], names[j], diff, diff - tc * se,
             diff + tc * se, t, float(pa)] for (i, j, diff, se, t), pa in zip(base, adj)]
    return _ph_df(rows, "t")


def posthoc_games_howell(names, data):
    k = len(data)
    rows = []
    for i, j in _pairs(k):
        a, b = data[i], data[j]
        vi, vj = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
        se = math.sqrt(vi + vj)
        df = (vi + vj) ** 2 / (vi ** 2 / (len(a) - 1) + vj ** 2 / (len(b) - 1))
        diff = a.mean() - b.mean()
        t = diff / se
        p = float(stats.studentized_range.sf(abs(t) * math.sqrt(2), k, df))
        qc = float(stats.studentized_range.ppf(1 - ALPHA, k, df))
        half = qc / math.sqrt(2) * se
        rows.append([f"{names[i]} vs {names[j]}", names[i], names[j], diff, diff - half,
                     diff + half, t, min(p, 1.0)])
    return _ph_df(rows, "t")


def posthoc_dunn(names, data, control=None):
    allv = np.concatenate(data)
    N = len(allv)
    ranks = stats.rankdata(allv)
    idx = np.cumsum([0] + [len(d) for d in data])
    mr = [ranks[idx[i]:idx[i + 1]].mean() for i in range(len(data))]
    _, counts = np.unique(allv, return_counts=True)
    tie = float(np.sum(counts ** 3 - counts))
    s2 = N * (N + 1) / 12 - tie / (12 * (N - 1))
    pairs = _pairs(len(data), control)
    raw, base = [], []
    for i, j in pairs:
        diff = mr[i] - mr[j]
        z = diff / math.sqrt(s2 * (1 / len(data[i]) + 1 / len(data[j])))
        raw.append(2 * stats.norm.sf(abs(z)))
        base.append((i, j, diff, z))
    adj = _adjust(raw, "bonferroni")
    rows = [[f"{names[i]} vs {names[j]}", names[i], names[j], diff, np.nan, np.nan, z, float(pa)]
            for (i, j, diff, z), pa in zip(base, adj)]
    df = _ph_df(rows, "z")
    df = df.rename(columns={"Differenza": "Diff. ranghi medi"}).drop(columns=["IC 95% inf", "IC 95% sup"])
    return df


# =============================================================== ANOVA a una via

def _comparisons_from(ph: pd.DataFrame):
    return [(r.G1, r.G2, float(r["P corretto"])) for _, r in ph.iterrows()] if ph is not None else []


def anova_oneway(groups: dict, posthoc: str = POSTHOC_ORD[0], control: str | None = None) -> Result:
    names = list(groups)
    data = [np.asarray(groups[n], float) for n in names]
    if len(data) < 2:
        raise ValueError(tr("L'ANOVA richiede almeno 2 gruppi."))
    if any(len(d) < 2 for d in data):
        raise ValueError(tr("Ogni gruppo deve avere almeno 2 valori."))
    k = len(data)
    ns = np.array([len(d) for d in data])
    N = ns.sum()
    grand = np.concatenate(data).mean()
    ssb = float(sum(n * (d.mean() - grand) ** 2 for n, d in zip(ns, data)))
    ssw = float(sum(((d - d.mean()) ** 2).sum() for d in data))
    dfb, dfw = k - 1, N - k
    msb, msw = ssb / dfb, ssw / dfw
    F = msb / msw
    p = float(stats.f.sf(F, dfb, dfw))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        bf = stats.levene(*data, center="median")
        bt = stats.bartlett(*data)
    anova_tab = pd.DataFrame({
        "Sorgente": ["Tra i gruppi (trattamento)", "Entro i gruppi (residui)", "Totale"],
        "SS": [ssb, ssw, ssb + ssw], "DF": [dfb, dfw, N - 1],
        "MS": [msb, msw, np.nan], "F": [F, np.nan, np.nan], "P": [p, np.nan, np.nan],
    })
    tab = _kv([
        ("F", f"F ({dfb}, {dfw}) = {fmt(F)}"), ("P", fmt_p(p)), ("Significatività", stars(p)),
        ("R²", fmt(ssb / (ssb + ssw))),
        ("Test di Brown-Forsythe (varianze)", f"F = {fmt(bf.statistic)}, {p_phrase(bf.pvalue)}"),
        ("Test di Bartlett (varianze)", f"χ² = {fmt(bt.statistic)}, {p_phrase(bt.pvalue)}"),
    ])
    r = Result(tr("ANOVA ordinaria a una via"), p,
               _signif_sentence(p, "La differenza tra le medie dei gruppi"), tab,
               extra={"Tabella ANOVA": anova_tab})
    if bf.pvalue < ALPHA:
        r.notes.append(tr("Le varianze dei gruppi differiscono (Brown-Forsythe P < 0.05): "
                       "valuta l'ANOVA di Welch."))
    ci = names.index(control) if control in names else 0
    ph = None
    if posthoc.startswith("Tukey"):
        ph = posthoc_tukey(names, data)
    elif posthoc.startswith("Dunnett"):
        ph = posthoc_dunnett(names, data, ci)
    elif posthoc.startswith("Šidák"):
        ph = posthoc_pooled(names, data, "sidak")
    elif posthoc.startswith("Holm"):
        ph = posthoc_pooled(names, data, "holm-sidak")
    elif posthoc.startswith("Bonferroni"):
        ph = posthoc_pooled(names, data, "bonferroni")
    r.posthoc = ph
    r.comparisons = _comparisons_from(ph)
    return r


def welch_anova(groups: dict, posthoc: str = POSTHOC_WELCH[0]) -> Result:
    names = list(groups)
    data = [np.asarray(groups[n], float) for n in names]
    if len(data) < 3 or any(len(d) < 2 for d in data):
        raise ValueError(tr("Servono almeno 3 gruppi con almeno 2 valori ciascuno."))
    k = len(data)
    ns = np.array([len(d) for d in data], float)
    means = np.array([d.mean() for d in data])
    var = np.array([d.var(ddof=1) for d in data])
    w = ns / var
    W = w.sum()
    mw = (w * means).sum() / W
    A = (w * (means - mw) ** 2).sum() / (k - 1)
    tmp = ((1 - w / W) ** 2 / (ns - 1)).sum()
    B = 1 + 2 * (k - 2) / (k ** 2 - 1) * tmp
    F = A / B
    df1, df2 = k - 1, (k ** 2 - 1) / (3 * tmp)
    p = float(stats.f.sf(F, df1, df2))
    tab = _kv([("F di Welch", f"F ({df1}, {fmt(df2)}) = {fmt(F)}"), ("P", fmt_p(p)),
               ("Significatività", stars(p))])
    r = Result(tr("ANOVA di Welch (varianze diverse)"), p,
               _signif_sentence(p, "La differenza tra le medie dei gruppi"), tab)
    if posthoc.startswith("Games"):
        r.posthoc = posthoc_games_howell(names, data)
        r.comparisons = _comparisons_from(r.posthoc)
    return r


def kruskal(groups: dict, posthoc: str = POSTHOC_KW[0], control=None) -> Result:
    names = list(groups)
    data = [np.asarray(groups[n], float) for n in names]
    if len(data) < 3:
        raise ValueError(tr("Il test di Kruskal-Wallis richiede almeno 3 gruppi."))
    res = stats.kruskal(*data)
    p = float(res.pvalue)
    allr = stats.rankdata(np.concatenate(data))
    idx = np.cumsum([0] + [len(d) for d in data])
    rows = [("H di Kruskal-Wallis", fmt(res.statistic)), ("P", fmt_p(p)),
            ("Significatività", stars(p))]
    rows += [(f"Rango medio {n}", fmt(allr[idx[i]:idx[i + 1]].mean())) for i, n in enumerate(names)]
    r = Result(tr("Test di Kruskal-Wallis"), p,
               _signif_sentence(p, "La differenza tra le distribuzioni dei gruppi"), _kv(rows))
    if posthoc.startswith("Dunn"):
        ci = (names.index(control) if control in names else 0) if "controllo" in posthoc else None
        r.posthoc = posthoc_dunn(names, data, ci)
        r.comparisons = _comparisons_from(r.posthoc)
    return r


def anova_rm(m: pd.DataFrame, posthoc: str = POSTHOC_RM[0], gg: bool = True) -> Result:
    names = [str(c) for c in m.columns]
    Y = m.to_numpy(float)
    n, k = Y.shape
    if k < 3 or n < 2:
        raise ValueError(tr("Servono almeno 3 condizioni e 2 soggetti con dati completi."))
    grand = Y.mean()
    ss_tot = float(((Y - grand) ** 2).sum())
    ss_subj = float(k * ((Y.mean(1) - grand) ** 2).sum())
    ss_cond = float(n * ((Y.mean(0) - grand) ** 2).sum())
    ss_err = ss_tot - ss_subj - ss_cond
    df_c, df_s = k - 1, n - 1
    df_e = df_c * df_s
    F = (ss_cond / df_c) / (ss_err / df_e)
    S = np.cov(Y, rowvar=False)
    C = np.eye(k) - 1.0 / k
    Sc = C @ S @ C
    eps = float(np.trace(Sc) ** 2 / ((k - 1) * np.trace(Sc @ Sc)))
    eps = min(1.0, max(eps, 1 / (k - 1)))
    p_unc = float(stats.f.sf(F, df_c, df_e))
    p_gg = float(stats.f.sf(F, eps * df_c, eps * df_e))
    p = p_gg if gg else p_unc
    Fs = (ss_subj / df_s) / (ss_err / df_e)
    p_s = float(stats.f.sf(Fs, df_s, df_e))
    anova_tab = pd.DataFrame({
        "Sorgente": ["Trattamento (tra le colonne)", "Soggetti (appaiamento)", "Residui", "Totale"],
        "SS": [ss_cond, ss_subj, ss_err, ss_tot], "DF": [df_c, df_s, df_e, n * k - 1],
        "MS": [ss_cond / df_c, ss_subj / df_s, ss_err / df_e, np.nan],
        "F": [F, Fs, np.nan, np.nan], "P": [p, p_s, np.nan, np.nan],
    })
    rows = [("Soggetti con dati completi", n),
            ("F", f"F ({fmt(df_c * (eps if gg else 1))}, {fmt(df_e * (eps if gg else 1))}) = {fmt(F)}"),
            ("P", fmt_p(p)), ("Significatività", stars(p)),
            ("Epsilon di Greenhouse-Geisser", fmt(eps)),
            ("Correzione di Geisser-Greenhouse", "applicata" if gg else "non applicata (sfericità assunta)"),
            ("R²", fmt(ss_cond / (ss_cond + ss_err))),
            ("Efficacia dell'appaiamento", f"F = {fmt(Fs)}, {p_phrase(p_s)}")]
    r = Result(tr("ANOVA a una via per misure ripetute"), p,
               _signif_sentence(p, "La differenza tra le condizioni"), _kv(rows),
               extra={"Tabella ANOVA": anova_tab})
    if posthoc != "Nessuno":
        method = "holm-sidak" if posthoc.startswith("Holm") else (
            "bonferroni" if posthoc.startswith("Bonf") else "sidak")
        control = 0 if "controllo" in posthoc else None
        pairs = _pairs(k, control)
        raw, base = [], []
        for i, j in pairs:
            d = Y[:, i] - Y[:, j]
            se = d.std(ddof=1) / math.sqrt(n)
            t = d.mean() / se if se > 0 else np.inf
            raw.append(2 * stats.t.sf(abs(t), n - 1))
            base.append((i, j, d.mean(), se, t))
        if posthoc.startswith("Dunnett"):
            adj, tc = _dunnett_paired([b[4] for b in base], n - 1)
        else:
            adj = _adjust(raw, method)
            tc = stats.t.ppf(1 - _ind_alpha(len(pairs), method) / 2, n - 1)
        rr = [[f"{names[i]} vs {names[j]}", names[i], names[j], md, md - tc * se, md + tc * se, t, float(pa)]
              for (i, j, md, se, t), pa in zip(base, adj)]
        r.posthoc = _ph_df(rr, "t")
        r.comparisons = _comparisons_from(r.posthoc)
        r.info.append(tr("I confronti usano la varianza delle differenze di ciascuna coppia "
                       "(non la MS residua comune), come raccomandato quando la sfericità è dubbia."))
    return r


def friedman(m: pd.DataFrame, posthoc: str = "Dunn (tutti contro tutti)") -> Result:
    names = [str(c) for c in m.columns]
    Y = m.to_numpy(float)
    n, k = Y.shape
    if k < 3 or n < 2:
        raise ValueError(tr("Servono almeno 3 condizioni e 2 soggetti con dati completi."))
    res = stats.friedmanchisquare(*[Y[:, j] for j in range(k)])
    pe = _friedman_exact_p(Y)
    p = pe if pe is not None else float(res.pvalue)
    R = np.apply_along_axis(stats.rankdata, 1, Y)
    rs = R.sum(0)
    rows = [("Soggetti", n), ("χ² di Friedman", fmt(res.statistic)), ("P", fmt_p(p)),
            ("Calcolo di P", "esatto" if pe is not None else "approssimazione χ²"),
            ("Significatività", stars(p))]
    rows += [(f"Somma dei ranghi {nm}", fmt(rs[i])) for i, nm in enumerate(names)]
    r = Result(tr("Test di Friedman"), p, _signif_sentence(p, "La differenza tra le condizioni"), _kv(rows))
    if posthoc.startswith("Dunn"):
        control = 0 if "controllo" in posthoc else None
        pairs = _pairs(k, control)
        se = math.sqrt(n * k * (k + 1) / 6)
        raw, base = [], []
        for i, j in pairs:
            z = (rs[i] - rs[j]) / se
            raw.append(2 * stats.norm.sf(abs(z)))
            base.append((i, j, rs[i] - rs[j], z))
        adj = _adjust(raw, "bonferroni")
        rr = [[f"{names[i]} vs {names[j]}", names[i], names[j], d, np.nan, np.nan, z, float(pa)]
              for (i, j, d, z), pa in zip(base, adj)]
        df = _ph_df(rr, "z").rename(columns={"Differenza": "Diff. somma ranghi"})
        r.posthoc = df.drop(columns=["IC 95% inf", "IC 95% sup"])
        r.comparisons = _comparisons_from(r.posthoc)
    return r


# =============================================================== ANOVA a due vie

TW_METHODS = ["Šidák", "Holm-Šidák", "Bonferroni", "Tukey"]


def prepare_long(df, col_a, col_b, col_y):
    d = pd.DataFrame({
        "A": df[col_a].astype("string").str.strip(),
        "B": df[col_b].astype("string").str.strip(),
        "Y": to_numeric(df[col_y]),
    }).dropna()
    d = d[(d.A != "") & (d.B != "")]
    d["A"] = pd.Categorical(d["A"], categories=list(dict.fromkeys(d["A"])))
    d["B"] = pd.Categorical(d["B"], categories=list(dict.fromkeys(d["B"])))
    return d


def anova_twoway(df, col_a, col_b, col_y, interaction=True, compare="B entro A",
                 method="Šidák") -> Result:
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm

    d = prepare_long(df, col_a, col_b, col_y)
    la, lb = list(d.A.cat.categories), list(d.B.cat.categories)
    if len(la) < 2 or len(lb) < 2:
        raise ValueError(tr("Ogni fattore deve avere almeno 2 livelli."))
    cnt = d.groupby(["A", "B"], observed=False).Y.count()
    if (cnt == 0).any():
        raise ValueError(tr("Alcune combinazioni dei due fattori non hanno dati: {c}",
                            c=", ".join(f"{a}/{b}" for (a, b), c in cnt.items() if c == 0)))
    formula = "Y ~ C(A, Sum) * C(B, Sum)" if interaction else "Y ~ C(A, Sum) + C(B, Sum)"
    if interaction and (cnt < 2).any():
        raise ValueError(tr("Per stimare l'interazione serve più di un valore per ogni combinazione; "
                         "togli la spunta all'interazione."))
    model = smf.ols(formula, data=d).fit()
    at = anova_lm(model, typ=3).drop(index="Intercept")
    rename = {"C(A, Sum)": col_a, "C(B, Sum)": col_b,
              "C(A, Sum):C(B, Sum)": "Interazione", "Residual": "Residui"}
    at.index = [rename.get(i, i) for i in at.index]
    ss_tot = float(((d.Y - d.Y.mean()) ** 2).sum())
    tab = pd.DataFrame({
        "Sorgente": at.index, "SS": at.sum_sq.values, "DF": at.df.values,
        "MS": (at.sum_sq / at.df).values, "F": at.F.values, "P": at["PR(>F)"].values,
    })
    tab["% variazione totale"] = tab.SS / ss_tot * 100
    tab["Significatività"] = tab.P.map(lambda p: stars(p) if np.isfinite(p) else "")
    main_rows = []
    conc = []
    for _, rw in tab.iterrows():
        if rw.Sorgente == "Residui":
            continue
        main_rows.append((rw.Sorgente, f"F ({int(rw.DF)}, {int(model.df_resid)}) = {fmt(rw.F)}, "
                                       f"{p_phrase(rw.P)} {stars(rw.P)}"))
        conc.append(tr("{src}: significativo ({p})", src=source_label(rw.Sorgente), p=p_phrase(rw.P))
                    if rw.P < ALPHA else
                    tr("{src}: non significativo ({p})", src=source_label(rw.Sorgente), p=p_phrase(rw.P)))
    cell = d.groupby(["A", "B"], observed=False).Y.agg(["count", "mean", "std"]).reset_index()
    cell["sem"] = cell["std"] / np.sqrt(cell["count"])
    cell.columns = [col_a, col_b, "N", "Media", "DS", "ES (SEM)"]
    p_int = float(tab.loc[tab.Sorgente == "Interazione", "P"].iloc[0]) if interaction else None
    r = Result(tr("ANOVA a due vie"), p_int, "; ".join(conc) + ".", _kv(main_rows),
               extra={"Tabella ANOVA": tab, "Medie per cella": cell}, p_label=tr("P dell'interazione"))
    if interaction and p_int is not None and p_int < ALPHA:
        r.notes.append(tr("L'interazione è significativa: l'effetto di un fattore dipende dal livello "
                       "dell'altro, quindi gli effetti principali vanno interpretati con cautela."))
    if compare != "Nessuno":
        mse, dfr = float(model.mse_resid), float(model.df_resid)
        means = d.groupby(["A", "B"], observed=False).Y.mean()
        ns = d.groupby(["A", "B"], observed=False).Y.count()
        outer, inner, swap = (la, lb, False) if compare == "B entro A" else (lb, la, True)
        base = []
        for o in outer:
            for i1, i2 in itertools.combinations(inner, 2):
                c1 = (i1, o) if swap else (o, i1)
                c2 = (i2, o) if swap else (o, i2)
                diff = means[c1] - means[c2]
                se = math.sqrt(mse * (1 / ns[c1] + 1 / ns[c2]))
                base.append((o, i1, i2, c1, c2, diff, se, diff / se))
        m = len(base)
        if method == "Tukey":
            kk = len(inner)
            pv = [float(stats.studentized_range.sf(abs(t) * math.sqrt(2), kk, dfr)) for *_, t in base]
            half_f = float(stats.studentized_range.ppf(1 - ALPHA, kk, dfr)) / math.sqrt(2)
        else:
            key = {"Šidák": "sidak", "Holm-Šidák": "holm-sidak", "Bonferroni": "bonferroni"}[method]
            raw = [2 * stats.t.sf(abs(t), dfr) for *_, t in base]
            pv = list(_adjust(raw, key))
            half_f = stats.t.ppf(1 - _ind_alpha(m, key) / 2, dfr)
        rows = []
        for (o, i1, i2, c1, c2, diff, se, t), p in zip(base, pv):
            rows.append([f"{o}: {i1} vs {i2}", c1, c2, diff, diff - half_f * se, diff + half_f * se,
                         t, min(1.0, float(p))])
        ph = _ph_df(rows, "t" if method != "Tukey" else "q/√2")
        r.comparisons = [(tuple(map(str, rw.G1)), tuple(map(str, rw.G2)), float(rw["P corretto"]))
                         for _, rw in ph.iterrows()]
        ph = ph.drop(columns=["G1", "G2"])
        r.posthoc = ph
    return r


# =============================================================== curve XY

@dataclass
class Model:
    name: str
    params: list
    equation: str
    prepare: Callable  # (x, y) -> (f, p0)
    inverse: Callable | None = None  # (y, p) -> x
    derived: Callable | None = None  # (p, lo, hi) -> list[(nome, val, lo, hi)]
    log_x: bool = False


def _mean_by_x(x, y):
    ux = np.unique(x)
    return ux, np.array([y[x == u].mean() for u in ux])


def _sign(x, y):
    if len(np.unique(x)) < 2:
        return 1.0
    r = stats.spearmanr(x, y).statistic
    return 1.0 if (not np.isfinite(r) or r >= 0) else -1.0


def _f4pl(x, bottom, top, logec50, hill):
    with np.errstate(over="ignore", invalid="ignore"):
        return bottom + (top - bottom) / (1 + 10 ** ((logec50 - x) * hill))


def _prep_4pl(x, y):
    ux, my = _mean_by_x(x, y)
    s = _sign(x, y)
    b, t = float(np.min(my)), float(np.max(my))
    logec = float(ux[np.argmin(np.abs(my - (b + t) / 2))])
    return _f4pl, [b, t, logec, s]


def _prep_3pl(x, y):
    f, p0 = _prep_4pl(x, y)
    s = p0[3]

    def f3(xx, bottom, top, logec50):
        return _f4pl(xx, bottom, top, logec50, s)
    f3.hill = s
    return f3, p0[:3]


def _inv_dose(y, p):
    b, t, l, h = p[0], p[1], p[2], p[3]
    with np.errstate(all="ignore"):
        return l - np.log10((t - b) / (np.asarray(y) - b) - 1) / h


def _der_dose(p, lo, hi):
    return [("EC50 / IC50 (= 10^LogEC50)", 10 ** p[2], 10 ** lo[2], 10 ** hi[2])]


def _f_lin(x, slope, intercept):
    return slope * x + intercept


def _prep_lin(x, y):
    s, q = np.polyfit(x, y, 1)
    return _f_lin, [s, q]


def _f_decay(x, y0, plateau, k):
    return (y0 - plateau) * np.exp(-k * x) + plateau


def _prep_decay(x, y):
    ux, my = _mean_by_x(x, y)
    span = float(np.ptp(ux)) or 1.0
    return _f_decay, [float(my[0]), float(my[-1]), math.log(2) / (span / 4)]


def _f_assoc(x, plateau, k):
    return plateau * (1 - np.exp(-k * x))


def _prep_assoc(x, y):
    ux, my = _mean_by_x(x, y)
    plateau = float(np.max(my))
    half = ux[np.argmax(my >= plateau / 2)]
    k = math.log(2) / half if half > 0 else 1.0 / (float(np.ptp(ux)) or 1.0)
    # raffinamento: stima di K a plateau fissato con una ricerca 1D robusta, poi fit completo
    grid = k * np.logspace(-2, 2, 81)
    sse = [np.sum((y - _f_assoc(x, plateau, g)) ** 2) for g in grid]
    return _f_assoc, [plateau, float(grid[int(np.argmin(sse))])]


def _f_growth(x, y0, k):
    with np.errstate(over="ignore"):
        return y0 * np.exp(k * x)


def _prep_growth(x, y):
    ux, my = _mean_by_x(x, y)
    span = float(np.ptp(ux)) or 1.0
    y0 = float(my[0]) if my[0] > 0 else float(np.max(my)) / 10
    k = math.log(max(my[-1], 1e-12) / max(y0, 1e-12)) / span if my[-1] > 0 else 0.1
    return _f_growth, [y0, k]


def _f_mm(x, vmax, km):
    return vmax * x / (km + x)


def _prep_mm(x, y):
    ux, my = _mean_by_x(x, y)
    vmax = float(np.max(my)) * 1.1
    km = float(ux[np.argmin(np.abs(my - vmax / 2))]) or float(np.median(ux))
    return _f_mm, [vmax, km]


MODELS = {
    "Retta (regressione lineare)": Model(
        "Retta (regressione lineare)", ["Pendenza", "Intercetta Y"], "Y = Pendenza·X + Intercetta",
        _prep_lin, inverse=lambda y, p: (np.asarray(y) - p[1]) / p[0],
        derived=lambda p, lo, hi: [("Intercetta X", -p[1] / p[0], np.nan, np.nan)]),
    "Dose-risposta, pendenza variabile (4 parametri)": Model(
        "Dose-risposta, pendenza variabile (4 parametri)", ["Bottom", "Top", "LogEC50", "HillSlope"],
        "Y = Bottom + (Top − Bottom) / (1 + 10^((LogEC50 − X)·HillSlope))",
        _prep_4pl, inverse=_inv_dose, derived=_der_dose, log_x=True),
    "Dose-risposta, pendenza standard (Hill = ±1)": Model(
        "Dose-risposta, pendenza standard (Hill = ±1)", ["Bottom", "Top", "LogEC50"],
        "Y = Bottom + (Top − Bottom) / (1 + 10^((LogEC50 − X)·(±1)))",
        _prep_3pl, inverse=None, derived=_der_dose, log_x=True),
    "Decadimento esponenziale a una fase": Model(
        "Decadimento esponenziale a una fase", ["Y0", "Plateau", "K"],
        "Y = (Y0 − Plateau)·exp(−K·X) + Plateau", _prep_decay,
        inverse=lambda y, p: -np.log((np.asarray(y) - p[1]) / (p[0] - p[1])) / p[2],
        derived=lambda p, lo, hi: [("Emivita (ln2/K)", math.log(2) / p[2],
                                    math.log(2) / hi[2] if hi[2] > 0 else np.nan,
                                    math.log(2) / lo[2] if lo[2] > 0 else np.nan),
                                   ("Tau (1/K)", 1 / p[2], np.nan, np.nan)]),
    "Associazione esponenziale (da zero a plateau)": Model(
        "Associazione esponenziale (da zero a plateau)", ["Plateau", "K"],
        "Y = Plateau·(1 − exp(−K·X))", _prep_assoc,
        inverse=lambda y, p: -np.log(1 - np.asarray(y) / p[0]) / p[1],
        derived=lambda p, lo, hi: [("Tempo di dimezzamento (ln2/K)", math.log(2) / p[1],
                                    math.log(2) / hi[1] if hi[1] > 0 else np.nan,
                                    math.log(2) / lo[1] if lo[1] > 0 else np.nan)]),
    "Crescita esponenziale": Model(
        "Crescita esponenziale", ["Y0", "K"], "Y = Y0·exp(K·X)", _prep_growth,
        inverse=lambda y, p: np.log(np.asarray(y) / p[0]) / p[1],
        derived=lambda p, lo, hi: [("Tempo di raddoppiamento (ln2/K)", math.log(2) / p[1],
                                    math.log(2) / hi[1] if hi[1] > 0 else np.nan,
                                    math.log(2) / lo[1] if lo[1] > 0 else np.nan)]),
    "Michaelis-Menten": Model(
        "Michaelis-Menten", ["Vmax", "Km"], "Y = Vmax·X / (Km + X)", _prep_mm,
        inverse=lambda y, p: p[1] * np.asarray(y) / (p[0] - np.asarray(y))),
}


@dataclass
class Fit:
    model: Model
    params: np.ndarray
    se: np.ndarray
    lo: np.ndarray
    hi: np.ndarray
    ss: float
    df: int
    n: int
    r2: float
    syx: float
    f: Callable
    table: pd.DataFrame
    gof: pd.DataFrame
    notes: list = field(default_factory=list)

    def predict(self, x):
        return self.f(np.asarray(x, float), *self.params)

    def interpolate(self, y):
        if self.model.inverse is None:
            # inversione numerica generica
            out = []
            for yy in np.atleast_1d(y):
                g = lambda xx: self.predict(xx) - yy
                xs = np.linspace(self._xmin, self._xmax, 400)
                v = g(xs)
                idx = np.where(np.sign(v[:-1]) != np.sign(v[1:]))[0]
                out.append(optimize.brentq(g, xs[idx[0]], xs[idx[0] + 1]) if len(idx) else np.nan)
            return np.array(out)
        with np.errstate(all="ignore"):
            return np.asarray(self.model.inverse(np.atleast_1d(np.asarray(y, float)), self.params), float)


def linear_ols(x, y):
    """Regressione lineare semplice in forma chiusa, con dati centrati (numericamente stabile)."""
    # Le somme usano math.fsum (somma esatta, poi un solo arrotondamento): il risultato non dipende
    # dall'ordine delle somme, quindi è identico su ogni computer e libreria di calcolo.
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    xm, ym = math.fsum(x) / n, math.fsum(y) / n
    dx, dy = x - xm, y - ym
    sxx = math.fsum(dx * dx)
    slope = math.fsum(dx * dy) / sxx
    intercept = ym - slope * xm
    resid = dy - slope * dx
    ss = math.fsum(resid * resid)
    s2 = ss / (n - 2)
    se = np.array([math.sqrt(s2 / sxx), math.sqrt(s2 * (1 / n + xm ** 2 / sxx))])
    return np.array([slope, intercept]), se, ss, n - 2


def least_squares_core(f, x, y, p0):
    """Motore dei minimi quadrati non lineari usato da tutti i modelli XY.

    Levenberg-Marquardt (scipy, MINPACK) con tolleranze strette; errori standard
    asintotici dalla matrice di covarianza scalata per la varianza residua.
    Restituisce (parametri, errori standard, somma dei quadrati residua, gradi di libertà).
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    k = len(p0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        popt, pcov = optimize.curve_fit(f, x, y, p0=p0, maxfev=50000,
                                        ftol=1e-15, xtol=1e-15, gtol=1e-15)
    ss = float(np.sum((y - f(x, *popt)) ** 2))
    se = np.sqrt(np.clip(np.diag(pcov), 0, None)) if np.all(np.isfinite(pcov)) else np.full(k, np.nan)
    return popt, se, ss, len(x) - k


def fit_curve(x, y, model_key: str) -> Fit:
    model = MODELS[model_key]
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    f, p0 = model.prepare(x, y)
    k, n = len(p0), len(x)
    if n <= k:
        raise ValueError(tr("Servono più di {k} punti per stimare {k} parametri (ne hai {n}).", k=k, n=n))
    if model_key.startswith("Retta"):
        popt, se, ss, df = linear_ols(x, y)
    else:
        popt, se, ss, df = least_squares_core(f, x, y, p0)
    sst = math.fsum((y - math.fsum(y) / len(y)) ** 2)
    r2 = 1 - ss / sst if sst > 0 else np.nan
    tc = stats.t.ppf(0.975, df)
    lo, hi = popt - tc * se, popt + tc * se
    rows = [{"Parametro": nm, "Valore": popt[i], "ES": se[i], "IC 95% inf": lo[i], "IC 95% sup": hi[i]}
            for i, nm in enumerate(model.params)]
    if model.derived:
        for nm, v, l, h in model.derived(popt, lo, hi):
            rows.append({"Parametro": nm, "Valore": v, "ES": np.nan, "IC 95% inf": l, "IC 95% sup": h})
    gof = [("R²", fmt(r2, 5)), ("Somma dei quadrati (SS)", fmt(ss)), ("Sy.x", fmt(math.sqrt(ss / df))),
           ("Gradi di libertà", str(df)), ("Punti analizzati", str(n))]
    notes = []
    if model_key.startswith("Retta"):
        t = popt[0] / se[0] if se[0] > 0 else np.inf
        pz = 2 * stats.t.sf(abs(t), df)
        gof.append(("La pendenza è diversa da zero?", f"{'sì' if pz < ALPHA else 'no'} ({p_phrase(pz)})"))
    if hasattr(f, "hill"):
        notes.append(tr("HillSlope fissato a {v0:+d} in base all'andamento dei dati.", v0=int(f.hill)))
    if not np.all(np.isfinite(se)):
        notes.append(tr("Intervalli di confidenza non stimabili: il modello è probabilmente "
                     "sovraparametrizzato per questi dati (es. manca un plateau)."))
    elif model.log_x and len(popt) >= 3 and (popt[2] < x.min() or popt[2] > x.max()):
        notes.append(tr("LogEC50 cade fuori dall'intervallo delle X misurate: stima poco affidabile."))
    fit = Fit(model, popt, se, lo, hi, ss, df, n, r2, math.sqrt(ss / df), f,
              pd.DataFrame(rows), pd.DataFrame(gof, columns=["Bontà dell'adattamento", "Valore"]), notes)
    fit._xmin, fit._xmax = float(x.min()), float(x.max())
    return fit


def compare_fits(datasets, model_key):
    """Test F della somma extra dei quadrati: una sola curva per tutti vs una curva per dataset."""
    sep = [fit_curve(x, y, model_key) for x, y in datasets]
    ss_s, df_s = sum(f.ss for f in sep), sum(f.df for f in sep)
    X = np.concatenate([np.asarray(x, float) for x, _ in datasets])
    Y = np.concatenate([np.asarray(y, float) for _, y in datasets])
    g = fit_curve(X, Y, model_key)
    F = ((g.ss - ss_s) / (g.df - df_s)) / (ss_s / df_s)
    p = float(stats.f.sf(F, g.df - df_s, df_s))
    return {"F": F, "DFn": g.df - df_s, "DFd": df_s, "P": p}


# =============================================================== sopravvivenza

def prepare_survival(df, col_t, col_e, col_g=None):
    d = pd.DataFrame({"tempo": to_numeric(df[col_t]), "evento": to_numeric(df[col_e])})
    d["gruppo"] = df[col_g].astype("string").str.strip() if col_g else tr("Tutti")
    d = d.dropna()
    d = d[d.gruppo != ""]
    if d.empty:
        raise ValueError(tr("Nessuna riga completa (tempo, evento, gruppo)."))
    if not set(np.unique(d.evento)).issubset({0.0, 1.0}):
        raise ValueError(tr("La colonna dell'evento deve contenere solo 1 (evento) e 0 (censurato)."))
    return d


def km_curve(t, e):
    t, e = np.asarray(t, float), np.asarray(e, float)
    ut = np.unique(t[e == 1])
    times, surv, se = [0.0], [1.0], [0.0]
    S, gw = 1.0, 0.0
    for u in ut:
        n = np.sum(t >= u)
        dth = np.sum((t == u) & (e == 1))
        S *= 1 - dth / n
        if n > dth:
            gw += dth / (n * (n - dth))
        times.append(float(u))
        surv.append(S)
        se.append(S * math.sqrt(gw))
    times, surv = np.array(times), np.array(surv)
    ct = np.sort(t[e == 0])
    cs = np.array([surv[np.searchsorted(times, c, side="right") - 1] for c in ct])
    med = np.nan
    below = np.where(surv <= 0.5)[0]
    if len(below):
        i = below[0]
        med = float(times[i])
        if abs(surv[i] - 0.5) < 1e-12 and i + 1 < len(times):
            med = (times[i] + times[i + 1]) / 2
    return {"t": times, "S": surv, "se": np.array(se), "censor_t": ct, "censor_S": cs, "median": med}


def logrank(t, e, g, weight=None):
    t, e, g = np.asarray(t, float), np.asarray(e, float), np.asarray(g)
    levels = list(dict.fromkeys(g))
    k = len(levels)
    O, E = np.zeros(k), np.zeros(k)
    V = np.zeros((k, k))
    for u in np.unique(t[e == 1]):
        risk = t >= u
        n = risk.sum()
        d = np.sum((t == u) & (e == 1))
        ni = np.array([np.sum(risk & (g == L)) for L in levels])
        di = np.array([np.sum((t == u) & (e == 1) & (g == L)) for L in levels])
        w = n if weight == "gb" else 1.0
        O += w * di
        E += w * ni * d / n
        if n > 1:
            V += w ** 2 * d * (n - d) / (n - 1) * (np.diag(ni / n) - np.outer(ni, ni) / n ** 2)
    U = (O - E)[:-1]
    chi2 = float(U @ np.linalg.pinv(V[:-1, :-1]) @ U)
    return levels, chi2, k - 1, float(stats.chi2.sf(chi2, k - 1)), O, E


def survival_analysis(df, col_t, col_e, col_g) -> tuple[Result, dict]:
    d = prepare_survival(df, col_t, col_e, col_g)
    levels = list(dict.fromkeys(d.gruppo))
    curves, rows = {}, []
    for L in levels:
        s = d[d.gruppo == L]
        c = km_curve(s.tempo, s.evento)
        curves[L] = c
        rows.append({"Gruppo": L, "N": len(s), "Eventi": int(s.evento.sum()),
                     "Censurati": int((s.evento == 0).sum()),
                     "Mediana di sopravvivenza": fmt(c["median"]) if np.isfinite(c["median"]) else "non raggiunta"})
    res = Result(tr("Curve di sopravvivenza di Kaplan-Meier"), extra={"Riepilogo per gruppo": pd.DataFrame(rows)})
    if len(levels) >= 2:
        _, chi, dfc, p, O, E = logrank(d.tempo, d.evento, d.gruppo)
        _, chi_gb, _, p_gb, _, _ = logrank(d.tempo, d.evento, d.gruppo, weight="gb")
        kv = [("Test log-rank (Mantel-Cox)", f"χ² = {fmt(chi)}, DF = {dfc}, {p_phrase(p)} {stars(p)}"),
              ("Test di Gehan-Breslow-Wilcoxon", f"χ² = {fmt(chi_gb)}, DF = {dfc}, {p_phrase(p_gb)} {stars(p_gb)}")]
        if len(levels) == 2:
            hr = (O[0] / E[0]) / (O[1] / E[1])
            se = math.sqrt(1 / E[0] + 1 / E[1])
            res.hr = (hr, hr * math.exp(-1.96 * se), hr * math.exp(1.96 * se), levels[0], levels[1])
            kv.append((f"Hazard ratio log-rank ({levels[0]} / {levels[1]})",
                       f"{fmt(hr)} (IC 95% {fmt(hr * math.exp(-1.96 * se))} ; {fmt(hr * math.exp(1.96 * se))})"))
            mr = [curves[L]["median"] for L in levels]
            if all(np.isfinite(mr)) and mr[1] > 0:
                kv.append((f"Rapporto tra mediane ({levels[0]} / {levels[1]})", fmt(mr[0] / mr[1])))
        res.table = _kv(kv)
        res.p = p
        res.conclusion = _signif_sentence(p, "La differenza tra le curve (log-rank)")
        if len(levels) == 2:
            res.comparisons = [(levels[0], levels[1], p)]
    return res, curves


# =============================================================== esportazione

def to_excel(tables: dict[str, pd.DataFrame]) -> bytes:
    import io
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        used = set()
        for name, df in tables.items():
            if df is None:
                continue
            sheet = "".join(ch for ch in name if ch not in '[]:*?/\\')[:31] or "Foglio"
            base, i = sheet, 2
            while sheet in used:
                sheet = f"{base[:28]}_{i}"
                i += 1
            used.add(sheet)
            df.to_excel(xw, sheet_name=sheet, index=False)
    return buf.getvalue()


# =============================================================== normalizzazioni

NORM_MODES = ["Nessuna", "Percentuale del controllo", "Fold change rispetto al controllo",
              "log2 fold change rispetto al controllo", "log10 dei valori"]
NORM_REF = ["Sulla media del gruppo di controllo", "Riga per riga (ogni esperimento sul proprio controllo)"]


def theoretical_value(mode):
    return {"Percentuale del controllo": 100.0, "Fold change rispetto al controllo": 1.0,
            "log2 fold change rispetto al controllo": 0.0}.get(mode, 0.0)


def _apply_norm(values, ref, mode):
    with np.errstate(divide="ignore", invalid="ignore"):
        if mode == "Percentuale del controllo":
            return values / ref * 100
        if mode == "Fold change rispetto al controllo":
            return values / ref
        if mode == "log2 fold change rispetto al controllo":
            return np.log2(values / ref)
    return values


def normalize_columns(df, mode, control=None, rowwise=False):
    """Normalizza una tabella a colonne (un gruppo per colonna)."""
    out = pd.DataFrame({str(c): to_numeric(df[c]) for c in df.columns})
    if mode == "Nessuna":
        return out
    if mode == "log10 dei valori":
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.log10(out.where(out > 0))
    if control not in out.columns:
        raise ValueError(tr("Scegli il gruppo di controllo."))
    if rowwise:
        ref = out[control]
        res = out.apply(lambda col: _apply_norm(col, ref, mode))
    else:
        ref = float(out[control].mean())
        if not np.isfinite(ref) or ref == 0:
            raise ValueError(tr("La media del controllo è zero o non calcolabile."))
        res = out.apply(lambda col: _apply_norm(col, ref, mode))
    return res.replace([np.inf, -np.inf], np.nan)


def normalize_long(d, mode, factor, ref_level, by_subject=False):
    """d con colonne A, B, Y (e S per i soggetti). Normalizza rispetto al livello ref_level del
    fattore `factor` ('A' o 'B'), calcolato entro ogni livello dell'altro fattore (e del soggetto)."""
    d = d.copy()
    if mode == "Nessuna":
        return d
    if mode == "log10 dei valori":
        d["Y"] = np.log10(d.Y.where(d.Y > 0))
        return d.dropna(subset=["Y"])
    other = "B" if factor == "A" else "A"
    keys = [other] + (["S"] if by_subject else [])
    ref = d[d[factor] == ref_level].groupby(keys, observed=True).Y.mean().rename("_ref")
    if ref.empty:
        raise ValueError(tr("Il livello di riferimento non ha dati."))
    d = d.join(ref, on=keys)
    if d["_ref"].isna().any():
        missing = d[d["_ref"].isna()][keys].drop_duplicates().astype(str).agg("/".join, axis=1).tolist()
        raise ValueError(tr("Manca il riferimento per: {g}", g=", ".join(missing[:6])))
    d["Y"] = _apply_norm(d.Y.to_numpy(float), d["_ref"].to_numpy(float), mode)
    return d.drop(columns="_ref").replace([np.inf, -np.inf], np.nan).dropna(subset=["Y"])


def one_sample_tests(groups: dict, mu: float, parametric=True, correction="holm-sidak") -> Result:
    rows, raw, keep = [], [], []
    skipped = []
    for name, v in groups.items():
        v = np.asarray(v, float)
        if len(v) < 2 or np.ptp(v) == 0:
            skipped.append(name)
            continue
        if parametric:
            r = stats.ttest_1samp(v, mu)
            se = v.std(ddof=1) / math.sqrt(len(v))
            tc = stats.t.ppf(0.975, len(v) - 1)
            d = v.mean() - mu
            rows.append([name, len(v), v.mean(), d, d - tc * se, d + tc * se, float(r.statistic)])
        else:
            r = stats.wilcoxon(v - mu)
            rows.append([name, len(v), np.median(v), np.median(v) - mu, np.nan, np.nan, float(r.statistic)])
        raw.append(float(r.pvalue))
        keep.append(name)
    if not rows:
        raise ValueError(tr("Nessun gruppo con almeno 2 valori non costanti."))
    adj = _adjust(raw, correction) if len(raw) > 1 else np.array(raw)
    cols = ["Gruppo", "N", "Media" if parametric else "Mediana", "Differenza dal valore teorico",
            "IC 95% inf", "IC 95% sup", "t" if parametric else "W", ]
    df = pd.DataFrame(rows, columns=cols)
    df["P"] = raw
    df["P corretto"] = adj
    df["Significatività"] = df["P corretto"].map(stars)
    name = (tr("Test t a un campione contro {mu}", mu=fmt(mu)) if parametric else
            tr("Test di Wilcoxon a un campione contro {mu}", mu=fmt(mu)))
    r = Result(name, None, "", None, posthoc=df)
    if len(raw) > 1:
        r.info.append(tr("P corretti per {n} confronti con il metodo di Holm-Šidák.", n=len(raw)))
    if skipped:
        r.notes.append(tr("Esclusi (valori costanti, per esempio il controllo normalizzato riga per riga): {g}",
                         g=", ".join(skipped)))
    sig = [n for n, p in zip(keep, adj) if p < ALPHA]
    r.conclusion = (tr("Differiscono significativamente da {mu}: {g}.", mu=fmt(mu), g=", ".join(sig)) if sig else
                    tr("Nessun gruppo differisce significativamente da {mu}.", mu=fmt(mu)))
    r.vs_value = pd.DataFrame({"Gruppo": keep, "P": adj})
    return r


# =============================================================== ANOVA a due vie per misure ripetute

def _helmert(k):
    """Matrice k x (k-1) di contrasti ortonormali, ortogonali al vettore di uni."""
    H = np.zeros((k, k - 1))
    for j in range(1, k):
        H[:j, j - 1] = 1
        H[j, j - 1] = -j
        H[:, j - 1] /= np.linalg.norm(H[:, j - 1])
    return H


def _gg(S):
    q = S.shape[0]
    tr = np.trace(S)
    eps = float(tr ** 2 / (q * np.trace(S @ S))) if tr > 0 else 1.0
    return min(1.0, max(eps, 1.0 / q))


def prepare_rm_long(df, col_s, col_a, col_b, col_y):
    d = prepare_long(df.assign(_S=df[col_s]), col_a, col_b, col_y)
    d["S"] = df.loc[d.index, col_s].astype("string").str.strip().to_numpy()
    d = d[d.S.notna() & (d.S != "")]
    return d


def anova_twoway_rm(df, col_s, col_a, col_b, col_y, design="mixed", compare="B entro A",
                    method="Šidák", gg=True) -> Result:
    """design: 'mixed' = A tra soggetti, B ripetuto; 'both' = A e B entrambi ripetuti."""
    d = prepare_rm_long(df, col_s, col_a, col_b, col_y)
    la, lb = list(d.A.cat.categories), list(d.B.cat.categories)
    a, b = len(la), len(lb)
    if a < 2 or b < 2:
        raise ValueError(tr("Ogni fattore deve avere almeno 2 livelli."))
    if d.duplicated(["S", "A", "B"]).any():
        dup = d[d.duplicated(["S", "A", "B"], keep=False)][["S", "A", "B"]].astype(str).agg("/".join, axis=1)
        raise ValueError(tr("Più di un valore per la stessa combinazione soggetto/livelli (es. {ex}): fai prima "
                            "la media delle repliche tecniche.", ex=", ".join(dup.unique()[:3])))
    rows_tab, eps_info = [], {}
    if design == "mixed":
        grp = d.groupby("S").A.nunique()
        if (grp > 1).any():
            raise ValueError(tr("Nel disegno misto ogni soggetto deve appartenere a un solo livello di {col_a}: {s} "
                                "compaiono in più livelli. Se ogni soggetto è stato misurato in tutti i livelli di "
                                "entrambi i fattori, scegli «misure ripetute su entrambi i fattori».", col_a=col_a,
                                s=", ".join(map(str, grp[grp > 1].index[:5]))))
        W = d.pivot_table(index="S", columns="B", values="Y", aggfunc="first", observed=False)
        W = W[lb]
        complete = W.dropna()
        dropped = len(W) - len(complete)
        g_of = d.drop_duplicates("S").set_index("S").A.loc[complete.index]
        Y = complete.to_numpy(float)
        N = len(Y)
        groups_idx = [np.where(g_of.to_numpy() == L)[0] for L in la]
        if any(len(ix) < 2 for ix in groups_idx):
            raise ValueError(tr("Ogni livello di {col_a} deve avere almeno 2 soggetti con dati completi.", col_a=col_a))
        ns = np.array([len(ix) for ix in groups_idx])
        # effetto tra soggetti (A) sui totali normalizzati
        z = Y.sum(1) / math.sqrt(b)
        zm = z.mean()
        ss_a = float(sum(n * (z[ix].mean() - zm) ** 2 for n, ix in zip(ns, groups_idx)))
        ss_sa = float(sum(((z[ix] - z[ix].mean()) ** 2).sum() for ix in groups_idx))
        df_a, df_sa = a - 1, N - a
        F_a = (ss_a / df_a) / (ss_sa / df_sa)
        p_a = float(stats.f.sf(F_a, df_a, df_sa))
        # effetti entro soggetti (B e A×B) sui contrasti
        T = Y @ _helmert(b)
        q = b - 1
        Tm = T.mean(0)
        ss_b = float(N * (Tm ** 2).sum())
        ss_ab = float(sum(n * ((T[ix].mean(0) - Tm) ** 2).sum() for n, ix in zip(ns, groups_idx)))
        resid = np.vstack([T[ix] - T[ix].mean(0) for ix in groups_idx])
        ss_e = float((resid ** 2).sum())
        df_b, df_ab, df_e = q, (a - 1) * q, (N - a) * q
        S = resid.T @ resid / (N - a)
        eps = _gg(S) if q > 1 else 1.0
        F_b = (ss_b / df_b) / (ss_e / df_e)
        F_ab = (ss_ab / df_ab) / (ss_e / df_e)
        e = eps if gg else 1.0
        p_b = float(stats.f.sf(F_b, df_b * e, df_e * e))
        p_ab = float(stats.f.sf(F_ab, df_ab * e, df_e * e))
        rows_tab = [
            (f"{col_a} (tra soggetti)", ss_a, df_a, F_a, p_a, df_sa, np.nan),
            ("Soggetti entro " + col_a + " (errore)", ss_sa, df_sa, np.nan, np.nan, np.nan, np.nan),
            (f"{col_b} (ripetuto)", ss_b, df_b, F_b, p_b, df_e, eps),
            ("Interazione", ss_ab, df_ab, F_ab, p_ab, df_e, eps),
            (f"Residui entro soggetti", ss_e, df_e, np.nan, np.nan, np.nan, np.nan),
        ]
        n_subj = N
        title = tr("ANOVA a due vie, misure ripetute su {b} (disegno misto)", b=col_b)
    else:
        W = d.pivot_table(index="S", columns=["A", "B"], values="Y", aggfunc="first", observed=False)
        cols = [(x, y) for x in la for y in lb]
        W = W.reindex(columns=pd.MultiIndex.from_tuples(cols))
        complete = W.dropna()
        dropped = len(W) - len(complete)
        Y = complete.to_numpy(float)
        N = len(Y)
        if N < 2:
            raise ValueError(tr("Servono almeno 2 soggetti misurati in tutte le combinazioni dei due fattori."))
        Ha, Hb = _helmert(a), _helmert(b)
        effects = {col_a: np.kron(Ha, np.ones((b, 1)) / math.sqrt(b)),
                   col_b: np.kron(np.ones((a, 1)) / math.sqrt(a), Hb),
                   "Interazione": np.kron(Ha, Hb)}
        for name, C in effects.items():
            T = Y @ C
            q = C.shape[1]
            Tm = T.mean(0)
            ss = float(N * (Tm ** 2).sum())
            R = T - Tm
            sse = float((R ** 2).sum())
            dfe = q * (N - 1)
            F = (ss / q) / (sse / dfe)
            eps = _gg(R.T @ R / (N - 1)) if q > 1 else 1.0
            e = eps if gg else 1.0
            p = float(stats.f.sf(F, q * e, dfe * e))
            rows_tab.append((name + " (ripetuto)", ss, q, F, p, dfe, eps))
            rows_tab.append((f"Residui per {name}", sse, dfe, np.nan, np.nan, np.nan, np.nan))
        n_subj = N
        title = tr("ANOVA a due vie, misure ripetute su entrambi i fattori")
    tab = pd.DataFrame(rows_tab, columns=["Sorgente", "SS", "DF", "F", "P", "DF errore", "Epsilon GG"])
    tab["MS"] = tab.SS / tab.DF
    tab = tab[["Sorgente", "SS", "DF", "MS", "F", "DF errore", "P", "Epsilon GG"]]
    tab["Significatività"] = tab.P.map(lambda p: stars(p) if np.isfinite(p) else "")
    eff = tab[tab.F.notna()]
    main_rows = [("Soggetti con dati completi", n_subj)]
    if dropped:
        main_rows.append(("Soggetti esclusi (dati incompleti)", dropped))
    for _, rw in eff.iterrows():
        e = rw["Epsilon GG"] if (gg and np.isfinite(rw["Epsilon GG"])) else 1.0
        main_rows.append((rw.Sorgente, f"F ({fmt(rw.DF * e)}, {fmt(rw['DF errore'] * e)}) = {fmt(rw.F)}, "
                                       f"{p_phrase(rw.P)} {stars(rw.P)}"))
    main_rows.append(("Correzione di Geisser-Greenhouse", "applicata agli effetti ripetuti" if gg else "non applicata"))
    p_int = float(eff[eff.Sorgente.str.startswith("Interazione")].P.iloc[0])
    conc = "; ".join(tr("{src}: significativo ({p})", src=source_label(rw.Sorgente), p=p_phrase(rw.P))
                     if rw.P < ALPHA else
                     tr("{src}: non significativo ({p})", src=source_label(rw.Sorgente), p=p_phrase(rw.P))
                     for _, rw in eff.iterrows()) + "."
    cell = d.groupby(["A", "B"], observed=False).Y.agg(["count", "mean", "std"]).reset_index()
    cell["sem"] = cell["std"] / np.sqrt(cell["count"])
    cell.columns = [col_a, col_b, "N", "Media", "DS", "ES (SEM)"]
    r = Result(title, p_int, conc, _kv(main_rows), extra={"Tabella ANOVA": tab, "Medie per cella": cell},
               p_label=tr("P dell'interazione"))
    if p_int < ALPHA:
        r.notes.append(tr("L'interazione è significativa: l'effetto di un fattore dipende dal livello dell'altro."))
    # confronti multipli
    if compare != "Nessuno":
        dd = d[d.S.isin(complete.index)]
        outer, inner, swap = (la, lb, False) if compare == "B entro A" else (lb, la, True)
        inner_fac = "A" if swap else "B"
        outer_fac = "B" if swap else "A"
        repeated_inner = (design == "both") or (inner_fac == "B")
        base = []
        for o in outer:
            sub = dd[dd[outer_fac] == o]
            for i1, i2 in itertools.combinations(inner, 2):
                x1 = sub[sub[inner_fac] == i1].set_index("S").Y
                x2 = sub[sub[inner_fac] == i2].set_index("S").Y
                if repeated_inner:
                    common = x1.index.intersection(x2.index)
                    dv = (x1[common] - x2[common]).to_numpy(float)
                    n = len(dv)
                    se = dv.std(ddof=1) / math.sqrt(n)
                    t = dv.mean() / se if se > 0 else np.inf
                    dfx = n - 1
                    diff = dv.mean()
                else:
                    v1, v2 = x1.to_numpy(float), x2.to_numpy(float)
                    s1, s2 = v1.var(ddof=1) / len(v1), v2.var(ddof=1) / len(v2)
                    se = math.sqrt(s1 + s2)
                    dfx = (s1 + s2) ** 2 / (s1 ** 2 / (len(v1) - 1) + s2 ** 2 / (len(v2) - 1))
                    diff = v1.mean() - v2.mean()
                    t = diff / se
                c1 = (i1, o) if swap else (o, i1)
                c2 = (i2, o) if swap else (o, i2)
                base.append((o, i1, i2, c1, c2, diff, se, t, dfx))
        key = {"Šidák": "sidak", "Holm-Šidák": "holm-sidak", "Bonferroni": "bonferroni"}.get(method, "sidak")
        raw = [2 * stats.t.sf(abs(t), dfx) for *_, t, dfx in base]
        adj = _adjust(raw, key)
        ia = _ind_alpha(len(base), key)
        rows = [[f"{o}: {i1} vs {i2}", c1, c2, diff, diff - stats.t.ppf(1 - ia / 2, dfx) * se,
                 diff + stats.t.ppf(1 - ia / 2, dfx) * se, t, float(p)]
                for (o, i1, i2, c1, c2, diff, se, t, dfx), p in zip(base, adj)]
        ph = _ph_df(rows, "t")
        r.comparisons = [(tuple(map(str, rw.G1)), tuple(map(str, rw.G2)), float(rw["P corretto"]))
                         for _, rw in ph.iterrows()]
        r.posthoc = ph.drop(columns=["G1", "G2"])
        corr = method if method != 'Tukey' else 'Šidák'
        r.info.append(tr("Confronti multipli: test t appaiati sui soggetti, correzione di {m}.", m=corr)
                      if repeated_inner else
                      tr("Confronti multipli: test t di Welch tra gruppi indipendenti, correzione di {m}.", m=corr))
    return r, d


# =============================================================== correlazione

def correlation(x, y) -> Result:
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    n = len(x)
    if n < 3:
        raise ValueError(tr("Servono almeno 3 coppie di valori."))
    pr = stats.pearsonr(x, y)
    r = float(pr.statistic)
    z, se = np.arctanh(r), 1 / math.sqrt(n - 3) if n > 3 else np.nan
    lo, hi = (np.tanh(z - 1.96 * se), np.tanh(z + 1.96 * se)) if n > 3 else (np.nan, np.nan)
    sp = stats.spearmanr(x, y)
    sp_pe = _spearman_exact_p(x, y)
    sp_p = sp_pe if sp_pe is not None else float(sp.pvalue)
    lin = stats.linregress(x, y)
    tab = _kv([
        ("Coppie analizzate", n),
        ("r di Pearson", fmt(r)), ("IC 95% di r", f"{fmt(lo)} ; {fmt(hi)}"), ("R²", fmt(r ** 2)),
        ("P (Pearson, due code)", f"{fmt_p(pr.pvalue)} {stars(pr.pvalue)}"),
        ("ρ di Spearman", fmt(sp.statistic)),
        ("P (Spearman, due code)", f"{fmt_p(sp_p)} {stars(sp_p)}"),
        ("Calcolo di P (Spearman)", "esatto" if sp_pe is not None else "approssimazione t"),
        ("Retta: pendenza", f"{fmt(lin.slope)} ± {fmt(lin.stderr)}"),
        ("Retta: intercetta", f"{fmt(lin.intercept)} ± {fmt(lin.intercept_stderr)}"),
    ])
    res = Result(tr("Correlazione"), float(pr.pvalue),
                 _signif_sentence(float(pr.pvalue), "La correlazione (Pearson)"), tab)
    res.fit = {"slope": lin.slope, "intercept": lin.intercept, "x": x, "y": y}
    return res


def regression_band(x, y, xs):
    """Banda di confidenza al 95% della retta di regressione."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    (slope, intercept), _, ss, dfr = linear_ols(x, y)
    s = math.sqrt(ss / dfr)
    xm = x.mean()
    sxx = ((x - xm) ** 2).sum()
    tc = stats.t.ppf(0.975, dfr)
    yhat = intercept + slope * xs
    half = tc * s * np.sqrt(1 / n + (xs - xm) ** 2 / sxx)
    return yhat, yhat - half, yhat + half


# =============================================================== volcano plot

def bh_adjust(p):
    p = np.asarray(p, float)
    out = np.full_like(p, np.nan)
    ok = np.isfinite(p)
    if ok.any():
        out[ok] = multipletests(p[ok], method="fdr_bh")[1]
    return out


def volcano_from_replicates(df, col_name, cols1, cols2, already_log=False, paired=False, welch=True,
                            pseudocount=0.0):
    """Gruppo 2 rispetto a gruppo 1: log2FC = log2(media2/media1) (o differenza se già in log2)."""
    A = np.column_stack([to_numeric(df[c]).to_numpy(float) for c in cols1])
    B = np.column_stack([to_numeric(df[c]).to_numpy(float) for c in cols2])
    if not already_log:
        with np.errstate(divide="ignore", invalid="ignore"):
            A = np.log2(np.where(A + pseudocount > 0, A + pseudocount, np.nan))
            B = np.log2(np.where(B + pseudocount > 0, B + pseudocount, np.nan))
    fc = np.nanmean(B, 1) - np.nanmean(A, 1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if paired:
            p = stats.ttest_rel(B, A, axis=1, nan_policy="omit").pvalue
        else:
            p = stats.ttest_ind(B, A, axis=1, equal_var=not welch, nan_policy="omit").pvalue
    p = np.asarray(p, float)
    names = df[col_name].astype("string").fillna("").to_numpy() if col_name else np.arange(1, len(df) + 1).astype(str)
    out = pd.DataFrame({"Nome": names, "log2FC": fc, "P": p})
    out["P aggiustato (BH)"] = bh_adjust(out.P)
    return out


def volcano_from_table(df, col_name, col_fc, col_p, col_padj=None, fc_is_log2=True):
    fc = to_numeric(df[col_fc]).to_numpy(float)
    if not fc_is_log2:
        with np.errstate(divide="ignore", invalid="ignore"):
            fc = np.log2(np.where(fc > 0, fc, np.nan))
    p = to_numeric(df[col_p]).to_numpy(float)
    names = df[col_name].astype("string").fillna("").to_numpy() if col_name else np.arange(1, len(df) + 1).astype(str)
    out = pd.DataFrame({"Nome": names, "log2FC": fc, "P": p})
    out["P aggiustato (BH)"] = to_numeric(df[col_padj]).to_numpy(float) if col_padj else bh_adjust(p)
    return out


def classify_volcano(v, fc_thr=1.0, p_thr=0.05, use_adj=True):
    pc = v["P aggiustato (BH)"] if use_adj else v["P"]
    v = v.copy()
    v["Esito"] = np.where((pc < p_thr) & (v.log2FC >= fc_thr), "Aumentato",
                          np.where((pc < p_thr) & (v.log2FC <= -fc_thr), "Diminuito", "Non significativo"))
    v.loc[~(np.isfinite(v.log2FC) & np.isfinite(pc)), "Esito"] = "Non valutabile"
    return v


# =============================================================== tabella raggruppata in stile Prism

def series_name(cols):
    import re
    n = re.sub(r"[\s_.\-]*(rep|r|#)?\s*\d+$", "", str(cols[0]), flags=re.I).strip()
    return n or str(cols[0])


def wide_grouped_to_long(df, reps, a_name="Fattore A", b_name="Gruppo", y_name="Valore"):
    """Tabella stile Prism: prima colonna = livelli del fattore A (una riga per livello);
    colonne successive = gruppi del fattore B, ciascuno con `reps` colonne adiacenti di repliche."""
    cols = list(df.columns)
    if len(cols) < 2:
        raise ValueError(tr("Servono la colonna con i livelli del primo fattore e almeno una colonna di valori."))
    acol, vals = cols[0], cols[1:]
    if len(vals) % reps:
        raise ValueError(tr("Le {v0} colonne di valori non si dividono in gruppi da {reps} repliche.", v0=len(vals), reps=reps))
    a_lev = df[acol].astype("string").str.strip()
    rows, groups = [], []
    for g in range(len(vals) // reps):
        cc = vals[g * reps:(g + 1) * reps]
        bname = series_name(cc) if reps > 1 else str(cc[0])
        if bname in groups:
            bname = f"{bname} ({g + 1})"
        groups.append(bname)
        for j, c in enumerate(cc, start=1):
            y = to_numeric(df[c])
            for a, v in zip(a_lev, y):
                if pd.notna(a) and a != "" and np.isfinite(v):
                    rows.append((a, bname, j, float(v)))
    if len({a_name, b_name, y_name}) < 3:
        raise ValueError(tr("I nomi dei due fattori e del valore devono essere diversi."))
    out = pd.DataFrame(rows, columns=[a_name, b_name, "_replica", y_name])
    if out.empty:
        raise ValueError(tr("Nessun valore numerico nella tabella."))
    return out, groups


def assign_subjects(long, a_name, b_name, design, rep_factor=None):
    """Deduce l'identità dei soggetti dalla posizione delle repliche (come fa Prism):
    entrambi ripetuti -> la replica j è lo stesso esperimento in tutte le celle;
    A ripetuto (righe) -> ogni sottocolonna è un soggetto seguito lungo le righe;
    B ripetuto (colonne) -> in ogni riga la replica j è lo stesso soggetto in tutti i gruppi."""
    d = long.copy()
    if design == "both":
        d.insert(0, "Soggetto", "Replica " + d["_replica"].astype(str))
    elif rep_factor == "A":
        d.insert(0, "Soggetto", d[b_name].astype(str) + " · " + d["_replica"].astype(str))
    else:
        d.insert(0, "Soggetto", d[a_name].astype(str) + " · " + d["_replica"].astype(str))
    return d


# =============================================================== controlli sul disegno sperimentale

def _min_p_mann_whitney(n1, n2):
    return min(1.0, 2 / math.comb(n1 + n2, n1))


def _min_p_wilcoxon(n):
    return min(1.0, 2 / 2 ** n)


def design_checks(groups: dict, paired=False, parametric=True, welch=False, rowwise_control=None,
                  vs_value=False, test_kind=None):
    """Restituisce una lista di (livello, messaggio) con livello 'warning' o 'info'."""
    out = []
    ns = {k: len(v) for k, v in groups.items()}
    if not ns:
        return out
    small = [k for k, n in ns.items() if n == 2]
    if small:
        out.append(("warning", tr("Solo 2 valori in: {g}. Con n = 2 la variabilità è stimata da due soli numeri: il "
                                 "test è formalmente calcolabile, ma la conclusione è molto fragile. Se possibile, "
                                 "aumenta il numero di esperimenti indipendenti.", g=", ".join(small))))
    if rowwise_control and rowwise_control in groups and not vs_value:
        out.append(("warning", tr("«{g}» è stato normalizzato riga per riga: vale sempre lo stesso numero e non ha "
                                 "variabilità. Confrontarlo con gli altri gruppi in un test t o in un'ANOVA non è "
                                 "corretto. Usa «Confronto con un valore teorico» oppure togli il controllo dai "
                                 "gruppi analizzati.", g=rowwise_control)))
    k = len(groups)
    if not paired and not vs_value and parametric and not welch and k >= 2:
        nmin, nmax = min(ns.values()), max(ns.values())
        sds = [np.std(v, ddof=1) for v in groups.values() if len(v) > 1]
        if nmin and nmax / nmin >= 2 and sds and max(sds) / max(min(sds), 1e-300) >= 2:
            out.append(("warning", tr("I gruppi hanno numerosità e variabilità molto diverse: in questa situazione il "
                                   "test classico può dare P troppo ottimistici. Valuta la correzione di Welch.")))
    if not parametric and k == 2 and not vs_value:
        (a, na), (b, nb) = list(ns.items())[:2]
        pmin = _min_p_wilcoxon(min(na, nb)) if paired else _min_p_mann_whitney(na, nb)
        if pmin > ALPHA:
            out.append(("warning", tr("Con questi numeri di osservazioni il test non parametrico non può mai dare "
                                     "P < 0.05 (il P più piccolo ottenibile è {p}), qualunque sia la differenza. Non "
                                     "è un risultato negativo: è un limite del disegno.", p=fmt_p(pmin))))
    if vs_value and not parametric:
        bad = [g for g, n in ns.items() if _min_p_wilcoxon(n) > ALPHA]
        if bad:
            out.append(("warning", tr("Il test di Wilcoxon a un campione non può dare P < 0.05 con meno di 6 "
                                      "valori: {g}.", g=", ".join(bad))))
    if min(ns.values()) < 8 and parametric:
        out.append(("info", tr("Con pochi valori per gruppo il test di normalità ha poca potenza: un P > 0.05 non "
                            "dimostra che i dati siano gaussiani. Conta anche ciò che sai della misura: densitometrie, "
                            "fold change e concentrazioni sono spesso asimmetrici, e il logaritmo può renderli gaussiani.")))
    out.append(("info", tr("n deve contare le repliche biologiche indipendenti (esperimenti eseguiti in giorni diversi, "
                        "animali, pazienti), non i pozzetti o le letture ripetute dello stesso campione. "
                        "Le repliche tecniche vanno prima mediate.")))
    return out


def grouped_checks(d):
    """d con colonne A, B, Y (formato lungo)."""
    out = []
    cnt = d.groupby(["A", "B"], observed=False).Y.count()
    small = [f"{a}/{b}" for (a, b), c in cnt.items() if 0 < c < 3]
    if small:
        out.append(("warning", tr("Meno di 3 valori nelle celle: {c}. Le stime e i confronti in queste celle sono "
                                  "fragili.", c=", ".join(small[:6]) + (" …" if len(small) > 6 else ""))))
    out.append(("info", tr("n deve contare le repliche biologiche indipendenti, non i pozzetti o le letture ripetute "
                        "dello stesso campione. Le repliche tecniche vanno prima mediate.")))
    return out


# =============================================================== dati annidati (SuperPlot)

def prepare_nested(df, col_c, col_r, col_y):
    d = pd.DataFrame({
        "C": df[col_c].astype("string").str.strip(),
        "R": df[col_r].astype("string").str.strip(),
        "Y": to_numeric(df[col_y]),
    }).dropna()
    d = d[(d.C != "") & (d.R != "")]
    d["C"] = pd.Categorical(d["C"], categories=list(dict.fromkeys(d["C"])))
    d["R"] = pd.Categorical(d["R"], categories=list(dict.fromkeys(d["R"])))
    return d.reset_index(drop=True)


def replicate_summary(d, how="Media"):
    g = d.groupby(["C", "R"], observed=True).Y
    s = g.agg(N="count", Media="mean", Mediana="median", DS="std").reset_index()
    s["Riepilogo"] = s["Media"] if how == "Media" else s["Mediana"]
    return s


def can_pair(d):
    conds = set(d.C.cat.categories)
    per_rep = d.groupby("R", observed=True).C.apply(lambda x: set(x.astype(str)))
    return len(per_rep) >= 2 and all(v == conds for v in per_rep)


def variance_components(d):
    """Unità = replica biologica entro condizione (esperimento × condizione).
    Componenti di varianza con il metodo dei momenti (ANOVA annidata, anche sbilanciata)."""
    d = d.assign(U=d.C.astype(str) + "␟" + d.R.astype(str))
    N = len(d)
    grand = d.Y.mean()
    um = d.groupby("U").Y.agg(["mean", "count"])
    cm = d.groupby("C", observed=True).Y.agg(["mean", "count"])
    a, U = len(cm), len(um)
    ss_w = float(((d.Y - d.U.map(um["mean"])) ** 2).sum())
    unit_c = d.drop_duplicates("U").set_index("U").C.astype(str)
    ss_u = float(sum(um.loc[u, "count"] * (um.loc[u, "mean"] - cm.loc[unit_c[u], "mean"]) ** 2 for u in um.index))
    ss_c = float(sum(cm.loc[c, "count"] * (cm.loc[c, "mean"] - grand) ** 2 for c in cm.index))
    df_c, df_u, df_w = a - 1, U - a, N - U
    ms_c = ss_c / df_c if df_c > 0 else np.nan
    ms_u = ss_u / df_u if df_u > 0 else np.nan
    ms_w = ss_w / df_w if df_w > 0 else np.nan
    # coefficiente n0 per disegni sbilanciati
    sum_sq = 0.0
    for c in cm.index:
        nij = um.loc[unit_c[unit_c == c].index, "count"].to_numpy(float)
        sum_sq += (nij ** 2).sum() / nij.sum()
    n0 = (N - sum_sq) / df_u if df_u > 0 else np.nan
    var_u = max(0.0, (ms_u - ms_w) / n0) if np.isfinite(ms_u) and np.isfinite(ms_w) and n0 > 0 else np.nan
    var_w = ms_w
    icc = var_u / (var_u + var_w) if np.isfinite(var_u) and (var_u + var_w) > 0 else np.nan
    F = ms_c / ms_u if (np.isfinite(ms_u) and ms_u > 0) else np.nan
    p = float(stats.f.sf(F, df_c, df_u)) if np.isfinite(F) else np.nan
    nbar = N / U
    return {"ss_c": ss_c, "ss_u": ss_u, "ss_w": ss_w, "df_c": df_c, "df_u": df_u, "df_w": df_w,
            "ms_c": ms_c, "ms_u": ms_u, "ms_w": ms_w, "F": F, "p": p, "var_u": var_u, "var_w": var_w,
            "icc": icc, "n_units": U, "n_cells": N, "nbar": nbar, "n0": n0,
            "n_eff": N / (1 + (nbar - 1) * icc) if np.isfinite(icc) else np.nan}


def nested_analysis(df, col_c, col_r, col_y, summary="Media", paired=False):
    d = prepare_nested(df, col_c, col_r, col_y)
    conds = list(d.C.cat.categories)
    if len(conds) < 2:
        raise ValueError(tr("Servono almeno due condizioni."))
    s = replicate_summary(d, summary)
    if paired and not can_pair(d):
        raise ValueError(tr("Non tutte le repliche contengono tutte le condizioni: togli la spunta «appaiati»."))
    k = len(conds)
    if paired:
        m = s.assign(C=s.C.astype(str), R=s.R.astype(str)).pivot(index="R", columns="C", values="Riepilogo")[[str(c) for c in conds]].dropna()
        m.columns = [str(c) for c in m.columns]
        if k == 2:
            res = ttest_paired(m)
        else:
            res = anova_rm(m, "Šidák (tutti contro tutti)", gg=True)
    else:
        groups = {c: s[s.C == c].Riepilogo.to_numpy(float) for c in conds}
        if any(len(v) < 2 for v in groups.values()):
            raise ValueError(tr("Ogni condizione deve avere almeno 2 repliche biologiche."))
        if k == 2:
            (n1, a), (n2, b) = groups.items()
            res = ttest_unpaired(n1, a, n2, b)
        else:
            res = anova_oneway(groups, "Tukey (tutti contro tutti)")
    res.title = (tr("{title}, sulle medie delle repliche biologiche", title=res.title) if summary == "Media" else
                 tr("{title}, sulle mediane delle repliche biologiche", title=res.title))
    n_rep = s.groupby("C", observed=True).R.nunique()
    n_cell = d.groupby("C", observed=True).Y.count()
    res.info.insert(0, tr("n del test = numero di repliche biologiche per condizione ({r}), non il numero di "
                          "cellule ({c}).", r=", ".join(f"{c}: {n_rep[c]}" for c in conds),
                          c=", ".join(f"{c}: {n_cell[c]}" for c in conds)))
    vc = variance_components(d)
    vt = pd.DataFrame({
        "Quantità": ["Varianza tra repliche biologiche (stessa condizione)", "Varianza tra cellule della stessa replica",
                     "Correlazione intra-replica (ICC)", "Cellule per replica (media)", "Cellule totali",
                     "n effettivo complessivo (cellule equivalenti indipendenti)"],
        "Valore": [fmt(vc["var_u"]), fmt(vc["var_w"]), fmt(vc["icc"]), fmt(vc["nbar"]), str(vc["n_cells"]),
                   fmt(vc["n_eff"])],
    })
    res.extra["Scomposizione della variabilità"] = vt
    if not paired:
        nested = pd.DataFrame({
            "Sorgente": ["Condizione", "Repliche entro condizione", "Cellule entro replica"],
            "SS": [vc["ss_c"], vc["ss_u"], vc["ss_w"]], "DF": [vc["df_c"], vc["df_u"], vc["df_w"]],
            "MS": [vc["ms_c"], vc["ms_u"], vc["ms_w"]], "F": [vc["F"], np.nan, np.nan], "P": [vc["p"], np.nan, np.nan]})
        res.extra["ANOVA annidata (tutte le cellule, replica come fattore casuale)"] = nested
        bal = d.groupby(["C", "R"], observed=True).Y.count().nunique() == 1
        res.info.append(tr("ANOVA annidata: F = MS condizione / MS repliche entro condizione; con lo stesso numero "
                           "di cellule per replica coincide con il test sulle medie.") if bal else
                        tr("ANOVA annidata: F = MS condizione / MS repliche entro condizione; il numero di cellule "
                           "per replica varia, quindi può differire leggermente dal test sulle medie, che resta "
                           "l'analisi principale."))
    # confronto ingenuo (sbagliato) a scopo didattico
    raw = {c: d[d.C == c].Y.to_numpy(float) for c in conds}
    if k == 2:
        p_naive = float(stats.ttest_ind(*raw.values()).pvalue)
        naive_name = "test t"
    else:
        p_naive = float(stats.f_oneway(*raw.values()).pvalue)
        naive_name = "ANOVA"
    res.naive = {"p": p_naive, "test": naive_name, "n": {c: len(v) for c, v in raw.items()}}
    res.summary = s
    res.paired = paired
    res.vc = vc
    return res, d


# =============================================================== confronti pianificati (due fattori)
#
# Pochi confronti scelti prima di vedere i dati: ciascuno con il suo test (t appaiato quando le due celle
# hanno gli stessi soggetti, altrimenti t di Welch), poi la correzione per il numero di confronti scelti.
# Sui dati in log il risultato si legge anche come rapporto.

PLANNED_CORR = ["Holm", "Bonferroni", "Nessuna"]


def _holm(p):
    p = np.asarray(p, float)
    order, m, out, run = np.argsort(p), len(p), np.empty(len(p)), 0.0
    for k, i in enumerate(order):
        run = max(run, (m - k) * p[i])
        out[i] = min(1.0, run)
    return out


def _cell(d, a, b):
    sel = d[(d.A.astype(str) == str(a)) & (d.B.astype(str) == str(b))]
    return sel.dropna(subset=["Y"])


def _pair_values(d, c1, c2):
    """(x1, x2, appaiato): valori delle due celle, allineati per soggetto se le celle hanno gli stessi soggetti."""
    x1, x2 = _cell(d, *c1), _cell(d, *c2)
    if "S" in d.columns:
        s1, s2 = x1.groupby(x1.S.astype(str)).Y.mean(), x2.groupby(x2.S.astype(str)).Y.mean()
        common = s1.index.intersection(s2.index)
        if len(common) >= 2 and len(common) >= 0.8 * max(len(s1), len(s2)):
            return s1[common].to_numpy(float), s2[common].to_numpy(float), True
    return x1.Y.to_numpy(float), x2.Y.to_numpy(float), False


def planned_comparisons(d: pd.DataFrame, pairs, correction="Holm", log_base=None) -> pd.DataFrame:
    """d: colonne A, B, Y (e S per i soggetti). pairs: [((a1, b1), (a2, b2)), …]; ogni riga confronta la
    seconda cella con la prima (differenza = seconda − prima)."""
    rows = []
    for c1, c2 in pairs:
        x1, x2, paired = _pair_values(d, c1, c2)
        if paired:
            diff = x2 - x1
            n = len(diff)
            if n < 2:
                raise ValueError(tr("Servono almeno due valori appaiati per {c}.", c=f"{c2} vs {c1}"))
            res = stats.ttest_rel(x2, x1)
            m, se, df_ = float(diff.mean()), float(diff.std(ddof=1) / math.sqrt(n)), n - 1
            same = f"{int((diff > 0).sum()) if m >= 0 else int((diff < 0).sum())}/{n}"
            try:
                pw = float(stats.wilcoxon(diff).pvalue) if n >= 2 and np.any(diff != 0) else np.nan
            except ValueError:
                pw = np.nan
            test = tr("t appaiato")
        else:
            if len(x1) < 2 or len(x2) < 2:
                raise ValueError(tr("Servono almeno due valori per cella in {c}.", c=f"{c2} vs {c1}"))
            res = stats.ttest_ind(x2, x1, equal_var=False)
            v1, v2 = x1.var(ddof=1) / len(x1), x2.var(ddof=1) / len(x2)
            m, se = float(x2.mean() - x1.mean()), float(math.sqrt(v1 + v2))
            df_ = float((v1 + v2) ** 2 / (v1 ** 2 / (len(x1) - 1) + v2 ** 2 / (len(x2) - 1)))
            n, same, test = f"{len(x1)} + {len(x2)}", "", tr("t di Welch")
            pw = float(stats.mannwhitneyu(x2, x1).pvalue)
        q = stats.t.ppf(1 - ALPHA / 2, df_)
        rows.append({"Confronto": f"{c2[0]}: {c2[1]} vs {c1[1]}" if str(c1[0]) == str(c2[0])
                     else (f"{c2[1]}: {c2[0]} vs {c1[0]}" if str(c1[1]) == str(c2[1])
                           else f"{c2[0]} {c2[1]} vs {c1[0]} {c1[1]}"),
                     "Test": test, "n": n, "Differenza": m, "IC 95% (basso)": m - q * se,
                     "IC 95% (alto)": m + q * se, "t": float(res.statistic), "DF": df_, "P": float(res.pvalue),
                     "Stessa direzione": same, "P di controllo (ranghi)": pw,
                     "_se": se, "_df": df_})
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    m_ = len(out)
    if correction == "Holm":
        out["P corretto"] = _holm(out.P)
        rank = out.P.rank(method="first").to_numpy() - 1          # 0 = il P più piccolo
        alphas = ALPHA / (m_ - rank)
    elif correction == "Bonferroni":
        out["P corretto"] = np.minimum(1.0, out.P * m_)
        alphas = np.full(m_, ALPHA / m_)
    else:
        out["P corretto"] = out.P
        alphas = np.full(m_, ALPHA)
    # intervalli coerenti con la correzione dei P: Bonferroni α/m; Holm α/(m − posizione nell'ordine dei P),
    # che per ogni confronto è la soglia usata dalla procedura di Holm
    qs = stats.t.ppf(1 - alphas / 2, out["_df"].to_numpy(float))
    out["IC corretto (basso)"] = out["Differenza"] - qs * out["_se"]
    out["IC corretto (alto)"] = out["Differenza"] + qs * out["_se"]
    out = out.drop(columns=["_se", "_df"])
    out["Significatività"] = [stars(p) for p in out["P corretto"]]
    if log_base:
        out.insert(4, "Rapporto", log_base ** out["Differenza"])
        out.insert(5, "Rapporto IC 95% (basso)", log_base ** out["IC 95% (basso)"])
        out.insert(6, "Rapporto IC 95% (alto)", log_base ** out["IC 95% (alto)"])
        out["Rapporto IC corretto (basso)"] = log_base ** out["IC corretto (basso)"]
        out["Rapporto IC corretto (alto)"] = log_base ** out["IC corretto (alto)"]
    return out


def effect_difference(d: pd.DataFrame, b1, b2, a1, a2, log_base=None) -> dict:
    """L'effetto di b2 rispetto a b1 è diverso tra a1 e a2? (Interazione ristretta a quattro celle.)
    Con gli stessi soggetti in tutte le celle: t a un campione sulle differenze tra gli effetti di ciascun
    soggetto; con soggetti diversi tra a1 e a2: t di Welch sugli effetti; senza soggetti: contrasto tra le
    medie delle quattro celle con l'errore di Welch-Satterthwaite."""
    def effects(a):
        if "S" not in d.columns:
            return None
        e1, e2 = _cell(d, a, b1), _cell(d, a, b2)
        s1, s2 = e1.groupby(e1.S.astype(str)).Y.mean(), e2.groupby(e2.S.astype(str)).Y.mean()
        common = s1.index.intersection(s2.index)
        return (s2[common] - s1[common]) if len(common) >= 2 else None
    ea1, ea2 = effects(a1), effects(a2)
    if ea1 is not None and ea2 is not None:
        common = ea1.index.intersection(ea2.index)
        if len(common) >= 2 and len(common) >= 0.8 * max(len(ea1), len(ea2)):
            dd = (ea2[common] - ea1[common]).to_numpy(float)
            res = stats.ttest_1samp(dd, 0.0)
            n, m, se, df_ = len(dd), float(dd.mean()), float(dd.std(ddof=1) / math.sqrt(len(dd))), len(dd) - 1
            test = tr("t a un campione sulle differenze tra gli effetti di ciascun soggetto")
        else:
            x1, x2 = ea1.to_numpy(float), ea2.to_numpy(float)
            res = stats.ttest_ind(x2, x1, equal_var=False)
            v1, v2 = x1.var(ddof=1) / len(x1), x2.var(ddof=1) / len(x2)
            n, m, se = len(x1) + len(x2), float(x2.mean() - x1.mean()), float(math.sqrt(v1 + v2))
            df_ = float((v1 + v2) ** 2 / (v1 ** 2 / (len(x1) - 1) + v2 ** 2 / (len(x2) - 1)))
            test = tr("t di Welch sugli effetti di ciascun soggetto")
        t_, p = float(res.statistic), float(res.pvalue)
    else:
        cells = [_cell(d, a, b).Y.to_numpy(float) for a, b in ((a2, b2), (a2, b1), (a1, b2), (a1, b1))]
        if any(len(c) < 2 for c in cells):
            raise ValueError(tr("Servono almeno due valori in ciascuna delle quattro celle."))
        w = [1, -1, -1, 1]
        m = float(sum(wi * c.mean() for wi, c in zip(w, cells)))
        vs = [c.var(ddof=1) / len(c) for c in cells]
        se = float(math.sqrt(sum(vs)))
        df_ = float(sum(vs) ** 2 / sum(v ** 2 / (len(c) - 1) for v, c in zip(vs, cells)))
        t_ = m / se
        p = float(2 * stats.t.sf(abs(t_), df_))
        n = sum(len(c) for c in cells)
        test = tr("contrasto tra le medie delle quattro celle (Welch)")
    q = stats.t.ppf(1 - ALPHA / 2, df_)
    out = {"Test": test, "n": n, "Differenza tra gli effetti": m, "IC 95% (basso)": m - q * se,
           "IC 95% (alto)": m + q * se, "t": t_, "DF": df_, "P": p}
    if log_base:
        out["Rapporto tra gli effetti"] = log_base ** m
        out["Rapporto IC 95% (basso)"] = log_base ** (m - q * se)
        out["Rapporto IC 95% (alto)"] = log_base ** (m + q * se)
    return out


def discordant_pairs(rows):
    """rows: [(cella1, cella2, P)]. Gruppi di confronti «paralleli» (la stessa coppia di condizioni in livelli
    diversi dell'altro fattore) in cui almeno uno è significativo e almeno uno no.
    Restituisce [(asse, (x1, x2), [(livello, P), …])], asse = "A" se la coppia è di livelli di B entro A."""
    groups = {}
    for c1, c2, p in rows:
        if str(c1[0]) == str(c2[0]):
            key, lev = ("A", (str(c1[1]), str(c2[1]))), str(c1[0])
        elif str(c1[1]) == str(c2[1]):
            key, lev = ("B", (str(c1[0]), str(c2[0]))), str(c1[1])
        else:
            continue
        groups.setdefault(key, []).append((lev, float(p)))
    out = []
    for (axis, pair), items in groups.items():
        if len(items) >= 2 and any(p < ALPHA for _, p in items) and any(p >= ALPHA for _, p in items):
            out.append((axis, pair, items))
    return out


def ratios_by_subject(d: pd.DataFrame, b1, b2, log_base=None) -> dict:
    """Per ogni livello di A, il rapporto b2/b1 di ciascun soggetto (dati appaiati). Sui dati in logaritmo il
    rapporto è base^(differenza); sui dati grezzi è il quoziente, che richiede valori positivi."""
    if "S" not in d.columns:
        raise ValueError(tr("Il grafico dei rapporti richiede dati appaiati (soggetto o esperimento)."))
    out = {}
    for a in dict.fromkeys(d.A.astype(str)):
        x1, x2 = _cell(d, a, b1), _cell(d, a, b2)
        s1, s2 = x1.groupby(x1.S.astype(str)).Y.mean(), x2.groupby(x2.S.astype(str)).Y.mean()
        common = [s for s in s1.index if s in s2.index]
        if not common:
            continue
        if log_base:
            r = log_base ** (s2[common] - s1[common])
        else:
            if (s1[common] <= 0).any() or (s2[common] <= 0).any():
                raise ValueError(tr("Per i rapporti servono valori positivi."))
            r = s2[common] / s1[common]
        out[a] = r.astype(float)
    return out
