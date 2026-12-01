"""
Validazione di StatLab sui NIST Statistical Reference Datasets (StRD).
I valori certificati sono letti direttamente dai file .dat di NIST in tests/nist/.

Soglie (LRE = cifre significative corrette, massimo 15):
  ANOVA bassa ≥ 12, media ≥ 8; univariata media ≥ 14, DS ≥ 8; Norris ≥ 13;
  non lineare: parametri ≥ 6, errori standard ≥ 5, somma dei quadrati ≥ 9.
"""
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stats_core as sc  # noqa: E402
from nist_reader import (HERE, NONLINEAR_MODELS, lre, read_anova, read_nonlinear,  # noqa: E402
                         read_norris, read_univariate)

ANOVA_MIN = {"SiRstv": 12, "SmLs01": 12, "SmLs02": 12, "SmLs03": 12,
             "AtmWtAg": 8, "SmLs04": 8, "SmLs05": 8, "SmLs06": 8}


def _anova_lres(groups, cert):
    t = sc.anova_oneway(groups, "Nessuno").extra["Tabella ANOVA"]
    est = dict(ss_b=t.SS[0], ss_w=t.SS[1], ms_b=t.MS[0], ms_w=t.MS[1], F=t.F[0],
               r2=t.SS[0] / (t.SS[0] + t.SS[1]), sd=np.sqrt(t.MS[1]))
    return {k: lre(est[k], cert[k]) for k in est}


@pytest.mark.parametrize("name", sorted(ANOVA_MIN))
def test_anova(name):
    cert, d = read_anova(HERE / "anova" / f"{name}.dat")
    G = {str(int(k)): d[d[:, 0] == k, 1] for k in np.unique(d[:, 0])}
    res = _anova_lres(G, cert)
    assert min(res.values()) >= ANOVA_MIN[name], res


@pytest.mark.parametrize("name", ["SmLs07", "SmLs08", "SmLs09"])
def test_anova_alta_difficolta(name):
    """Valori con 13 cifre significative: la doppia precisione li arrotonda già in lettura.
    (1) Con dati letti in modo esatto l'algoritmo di StatLab ritrova tutte le cifre;
    (2) con la normale lettura in virgola mobile si ottengono circa 3-4 cifre: è il limite
        della rappresentazione dei dati, verificato qui per accorgersi di eventuali peggioramenti."""
    path = HERE / "anova" / f"{name}.dat"
    cert, d = read_anova(path)
    lines = path.read_text(encoding="latin-1").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("Data:"))
    G = {}
    for l in lines[start + 1:]:
        p = l.split()
        if len(p) != 2:
            continue
        try:
            v = Decimal(p[1])
        except InvalidOperation:
            continue
        G.setdefault(p[0], []).append(float(v - Decimal("1000000000000")))
    exact = _anova_lres({k: np.array(v) for k, v in G.items()}, cert)
    assert min(exact.values()) >= 12, exact
    Gf = {str(int(k)): d[d[:, 0] == k, 1] for k in np.unique(d[:, 0])}
    assert min(_anova_lres(Gf, cert).values()) >= 2.5


UNIV = ["PiDigits", "Lottery", "Lew", "Mavro", "Michelso", "NumAcc1", "NumAcc2", "NumAcc3", "NumAcc4"]


@pytest.mark.parametrize("name", UNIV)
def test_univariata(name):
    cert, x = read_univariate(HERE / "univariata" / f"{name}.dat")
    d = sc.descriptives({"x": x}).iloc[0]
    assert lre(d["Media"], cert["mean"]) >= 14
    assert lre(d["DS"], cert["sd"]) >= 8


def test_norris_regressione_lineare():
    cert, x, y = read_norris(HERE / "lineare" / "Norris.dat")
    f = sc.fit_curve(x, y, "Retta (regressione lineare)")
    pairs = [(f.params[0], cert["b1"]), (f.params[1], cert["b0"]), (f.se[0], cert["se_b1"]),
             (f.se[1], cert["se_b0"]), (f.syx, cert["rsd"]), (f.r2, cert["r2"]), (f.ss, cert["ss_res"])]
    assert min(lre(a, b) for a, b in pairs) >= 13


NONLIN = ["Misra1a", "Chwirut2", "DanWood", "Misra1b", "Kirby2", "MGH17", "Roszman1", "Misra1c",
          "Thurber", "Eckerle4", "Rat43", "MGH09", "BoxBOD"]
CASES = [(n, s) for n in NONLIN for s in ("start1", "start2")]


@pytest.mark.parametrize("name,start", CASES)
def test_nonlineare(name, start):
    if (name, start) == ("BoxBOD", "start1"):
        pytest.xfail("Punto di partenza NIST b = (1, 1), lontanissimo dalla soluzione: "
                     "Levenberg-Marquardt converge su un minimo locale (curva piatta). "
                     "Con i valori iniziali automatici di StatLab il fit riesce: vedi test sotto.")
    cert, x, y = read_nonlinear(HERE / "nonlineare" / f"{name}.dat")
    popt, se, ss, _ = sc.least_squares_core(NONLINEAR_MODELS[name], x, y, cert[start])
    assert min(lre(a, b) for a, b in zip(popt, cert["params"])) >= 6
    assert min(lre(a, b) for a, b in zip(se, cert["se"])) >= 5
    assert lre(ss, cert["rss"]) >= 9


@pytest.mark.parametrize("name", ["Misra1a", "BoxBOD"])
def test_valori_iniziali_automatici(name):
    """Stesso modello del menu dell'app, ma con i valori iniziali stimati da StatLab."""
    cert, x, y = read_nonlinear(HERE / "nonlineare" / f"{name}.dat")
    f = sc.fit_curve(x, y, "Associazione esponenziale (da zero a plateau)")
    assert min(lre(a, b) for a, b in zip(f.params, cert["params"])) >= 6
    assert min(lre(a, b) for a, b in zip(f.se, cert["se"])) >= 5
