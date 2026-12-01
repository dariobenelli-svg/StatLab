"""Lettura dei file NIST StRD (https://www.itl.nist.gov/div898/strd/) e calcolo del LRE.

LRE (log relative error) = numero di cifre significative corrette rispetto al valore certificato:
    LRE = -log10(|stimato - certificato| / |certificato|), limitato a 15 (o a 0 se negativo).
"""
from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent / "nist"
NUM = r"[-+]?\d*\.?\d+(?:[EeDd][-+]?\d+)?"

NONLINEAR_MODELS = {
    "Misra1a": lambda x, b1, b2: b1 * (1 - np.exp(-b2 * x)),
    "Chwirut2": lambda x, b1, b2, b3: np.exp(-b1 * x) / (b2 + b3 * x),
    "DanWood": lambda x, b1, b2: b1 * x ** b2,
    "Misra1b": lambda x, b1, b2: b1 * (1 - (1 + b2 * x / 2) ** (-2)),
    "Kirby2": lambda x, b1, b2, b3, b4, b5: (b1 + b2 * x + b3 * x ** 2) / (1 + b4 * x + b5 * x ** 2),
    "MGH17": lambda x, b1, b2, b3, b4, b5: b1 + b2 * np.exp(-x * b4) + b3 * np.exp(-x * b5),
    "Roszman1": lambda x, b1, b2, b3, b4: b1 - b2 * x - np.arctan(b3 / (x - b4)) / np.pi,
    "Misra1c": lambda x, b1, b2: b1 * (1 - (1 + 2 * b2 * x) ** (-0.5)),
    "Thurber": lambda x, b1, b2, b3, b4, b5, b6, b7: (b1 + b2 * x + b3 * x ** 2 + b4 * x ** 3)
                                                     / (1 + b5 * x + b6 * x ** 2 + b7 * x ** 3),
    "Eckerle4": lambda x, b1, b2, b3: (b1 / b2) * np.exp(-0.5 * ((x - b3) / b2) ** 2),
    "Rat43": lambda x, b1, b2, b3, b4: b1 / ((1 + np.exp(b2 - b3 * x)) ** (1 / b4)),
    "MGH09": lambda x, b1, b2, b3, b4: b1 * (x ** 2 + x * b2) / (x ** 2 + x * b3 + b4),
    "BoxBOD": lambda x, b1, b2: b1 * (1 - np.exp(-b2 * x)),
}


def lre(est, cert) -> float:
    est, cert = float(est), float(cert)
    if not math.isfinite(est):
        return 0.0
    if est == cert:
        return 15.0
    if cert == 0:
        return min(15.0, max(0.0, -math.log10(abs(est))))
    return min(15.0, max(0.0, -math.log10(abs(est - cert) / abs(cert))))


def _f(s):
    return float(s.replace("D", "E").replace("d", "e"))


def _lines(path):
    return Path(path).read_text(encoding="latin-1").splitlines()


def _data_after(lines, marker_regex, skip=0):
    for i, l in enumerate(lines):
        if re.match(marker_regex, l.strip()):
            rows = []
            for m in lines[i + 1 + skip:]:
                nums = re.findall(NUM, m)
                if nums and len(nums) == len(m.split()):
                    rows.append([_f(v) for v in nums])
            return np.array(rows)
    raise ValueError("sezione dati non trovata")


def read_anova(path):
    L = _lines(path)
    cert = {}
    for l in L:
        if l.startswith("Between"):
            v = re.findall(NUM, l)
            cert.update(df_b=_f(v[-4]), ss_b=_f(v[-3]), ms_b=_f(v[-2]), F=_f(v[-1]))
        elif l.startswith("Within"):
            v = re.findall(NUM, l)
            cert.update(df_w=_f(v[-3]), ss_w=_f(v[-2]), ms_w=_f(v[-1]))
        elif "Certified R-Squared" in l:
            cert["r2"] = _f(re.findall(NUM, l)[-1])
        elif l.strip().startswith("Standard Deviation") and "Residual" in "".join(L):
            cert["sd"] = _f(re.findall(NUM, l)[-1])
    data = _data_after(L, r"^Data:")
    return cert, data


def read_univariate(path):
    L = _lines(path)
    cert = {}
    for l in L:
        if "ybar:" in l:
            cert["mean"] = _f(l.split("ybar:")[1].split()[0])
        elif "s:" in l and "Standard Deviation" in l:
            cert["sd"] = _f(l.split("s:")[1].split()[0])
        elif "r(1):" in l:
            cert["r1"] = _f(l.split("r(1):")[1].split()[0])
    data = _data_after(L, r"^Data:", skip=1)[:, 0]
    return cert, data


def read_nonlinear(path):
    L = _lines(path)
    start1, start2, par, sd = [], [], [], []
    cert = {}
    for l in L:
        m = re.match(r"^\s*b(\d+)\s*=\s*(.*)$", l)
        if m:
            v = [_f(t) for t in re.findall(NUM, m.group(2))]
            start1.append(v[0]); start2.append(v[1]); par.append(v[2]); sd.append(v[3])
        elif l.startswith("Residual Sum of Squares"):
            cert["rss"] = _f(re.findall(NUM, l)[-1])
        elif l.startswith("Residual Standard Deviation"):
            cert["rsd"] = _f(re.findall(NUM, l)[-1])
    cert.update(start1=np.array(start1), start2=np.array(start2), params=np.array(par), se=np.array(sd))
    data = _data_after(L, r"^Data:\s+y\s+x")
    return cert, data[:, 1], data[:, 0]  # x, y


def read_norris(path):
    L = _lines(path)
    cert = {}
    for l in L:
        s = l.strip()
        if s.startswith("B0"):
            v = re.findall(NUM, s[2:]); cert["b0"], cert["se_b0"] = _f(v[0]), _f(v[1])
        elif s.startswith("B1"):
            v = re.findall(NUM, s[2:]); cert["b1"], cert["se_b1"] = _f(v[0]), _f(v[1])
        elif s.startswith("Standard Deviation") and re.findall(NUM, s) and "rsd" not in cert:
            cert["rsd"] = _f(re.findall(NUM, s)[-1])
        elif s.startswith("R-Squared"):
            cert["r2"] = _f(re.findall(NUM, s)[-1])
        elif s.startswith("Regression"):
            v = re.findall(NUM, s); cert["ss_reg"], cert["F"] = _f(v[1]), _f(v[3])
        elif s.startswith("Residual") and len(re.findall(NUM, s)) >= 3:
            v = re.findall(NUM, s); cert["ss_res"] = _f(v[1])
    data = _data_after(L, r"^Data:\s+y\s+x")
    return cert, data[:, 1], data[:, 0]
