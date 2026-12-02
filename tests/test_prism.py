"""Confronto con i risultati di GraphPad Prism sugli esercizi del corso Babraham
«Introduction to Statistics with GraphPad Prism» (Anne Segonds-Pichon, Babraham Bioinformatics).

I dati del corso sono distribuiti con una licenza Creative Commons non commerciale, diversa da quella
di StatLab, quindi non sono inclusi nel repository. Il test li cerca, in quest'ordine:

1. nel file indicato dalla variabile d'ambiente STATLAB_BABRAHAM_ZIP;
2. in tests/.dati_babraham/GraphPad_course_datasets.zip (cartella esclusa dal repository);
3. scaricandoli dal sito Babraham e salvandoli nella cartella del punto 2.

Se i dati non sono disponibili (per esempio senza rete), i test che li usano vengono saltati.
I valori attesi sono quelli calcolati da Prism nel materiale del corso."""
import io
import os
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import stats_core as sc

URL = "https://www.bioinformatics.babraham.ac.uk/training/GraphPadPrism/GraphPad_course_datasets.zip"
CACHE = Path(__file__).resolve().parent / ".dati_babraham" / "GraphPad_course_datasets.zip"


@pytest.fixture(scope="module")
def corso():
    candidates = [Path(os.environ["STATLAB_BABRAHAM_ZIP"])] if os.environ.get("STATLAB_BABRAHAM_ZIP") else []
    candidates.append(CACHE)
    for c in candidates:
        if c.is_file():
            return zipfile.ZipFile(c)
    try:
        with urllib.request.urlopen(URL, timeout=30) as r:
            raw = r.read()
        zf = zipfile.ZipFile(io.BytesIO(raw))
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"dati del corso Babraham non disponibili ({e})")
    try:
        CACHE.parent.mkdir(exist_ok=True)
        CACHE.write_bytes(raw)
    except OSError:
        pass
    return zf


def _leggi(zf, nome):
    with zf.open(nome) as f:
        data = io.BytesIO(f.read())
    return pd.read_csv(data) if nome.endswith(".csv") else pd.read_excel(data)


def _p(table, label):
    v = table.set_index("Parametro").loc[label, "Valore"]
    return float(str(v).split()[0])


# ------------------------------------------------------------------ con i dati del corso

def test_mann_whitney_valori_pari_p_esatta(corso):
    d = _leggi(corso, "Tshirts.xlsx")
    r = sc.mann_whitney("Cambridge", d.Cambridge.dropna().to_numpy(float),
                        "Oxford", d.Oxford.dropna().to_numpy(float))
    assert r.p == pytest.approx(0.00373, abs=5e-5)          # Prism: 0.0037
    tab = r.table.set_index("Parametro")["Valore"]
    assert tab["Calcolo di P"] == "esatto"
    assert float(tab["U di Mann-Whitney"]) == 5              # Prism: U = 5


def test_spearman_p_esatta(corso):
    d = _leggi(corso, "Dominance.csv")
    r = sc.correlation(d["dominance"].to_numpy(float), d["eggs per gram"].to_numpy(float))
    assert _p(r.table, "P (Spearman, due code)") == pytest.approx(0.0167, abs=1e-4)   # Prism: 0.017
    assert r.table.set_index("Parametro").loc["Calcolo di P (Spearman)", "Valore"] == "esatto"


def test_friedman_p_esatta_e_dunn(corso):
    v = _leggi(corso, "violin.xlsx").pivot(index="Rater", columns="Violin", values="Likert")
    r = sc.friedman(v)
    assert r.p == pytest.approx(0.00326, abs=5e-5)          # Prism: 0.0033
    assert r.table.set_index("Parametro").loc["Calcolo di P", "Valore"] == "esatto"
    ph = r.posthoc.set_index("Confronto")
    assert ph.loc["A vs C", "P corretto"] == pytest.approx(0.0052, abs=1e-4)   # Prism: 0.0052


def test_anova_rm_dunnett_appaiato_neutrophils(corso):
    m = _leggi(corso, "Neutrophils.xlsx").set_index("Unnamed: 0").T.astype(float)
    r = sc.anova_rm(m, posthoc="Dunnett (ognuno contro il controllo)")
    got = {c: float(v) for c, v in r.posthoc.set_index("Confronto")["P corretto"].items()}
    exp = {"KO": 0.0023, "KO+T1": 0.4941, "KO+T2": 0.0067}            # Prism
    for g, pv in exp.items():
        key = next(c for c in got if g in c.split(" vs ") and "WT" in c)
        assert got[key] == pytest.approx(pv, abs=2e-4), key


# ------------------------------------------------------------------ senza dati esterni

def test_mann_whitney_senza_pari_coincide_con_scipy():
    from scipy import stats
    rng = np.random.default_rng(3)
    a, b = rng.normal(size=7), rng.normal(size=9)
    r = sc.mann_whitney("a", a, "b", b)
    assert r.p == pytest.approx(stats.mannwhitneyu(a, b, method="exact").pvalue, rel=1e-9)


def test_spearman_campione_grande_usa_approssimazione():
    rng = np.random.default_rng(4)
    r = sc.correlation(rng.normal(size=20), rng.normal(size=20))
    assert r.table.set_index("Parametro").loc["Calcolo di P (Spearman)", "Valore"] == "approssimazione t"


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
