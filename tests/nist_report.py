"""Rapporto di validazione NIST StRD per StatLab: python tests/nist_report.py"""
import sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stats_core as sc
from nist_reader import HERE, NONLINEAR_MODELS, lre, read_anova, read_nonlinear, read_norris, read_univariate

LEVEL = {"SiRstv": "bassa", "SmLs01": "bassa", "SmLs02": "bassa", "SmLs03": "bassa", "AtmWtAg": "media",
         "SmLs04": "media", "SmLs05": "media", "SmLs06": "media", "SmLs07": "alta", "SmLs08": "alta",
         "SmLs09": "alta", "PiDigits": "bassa", "Lottery": "bassa", "Lew": "bassa", "Mavro": "bassa",
         "Michelso": "bassa", "NumAcc1": "bassa", "NumAcc2": "media", "NumAcc3": "media", "NumAcc4": "alta",
         "Norris": "bassa", "Misra1a": "bassa", "Chwirut2": "bassa", "DanWood": "bassa", "Misra1b": "bassa",
         "Kirby2": "media", "MGH17": "media", "Roszman1": "media", "Misra1c": "media", "Thurber": "alta",
         "Eckerle4": "alta", "Rat43": "alta", "MGH09": "alta", "BoxBOD": "alta"}


def anova_rows():
    out = []
    for p in sorted((HERE / "anova").glob("*.dat")):
        cert, d = read_anova(p)
        G = {str(int(k)): d[d[:, 0] == k, 1] for k in np.unique(d[:, 0])}
        t = sc.anova_oneway(G, "Nessuno").extra["Tabella ANOVA"]
        est = dict(ss_b=t.SS[0], ss_w=t.SS[1], ms_b=t.MS[0], ms_w=t.MS[1], F=t.F[0],
                   r2=t.SS[0] / (t.SS[0] + t.SS[1]), sd=np.sqrt(t.MS[1]))
        out.append((p.stem, {k: lre(est[k], cert[k]) for k in est}))
    return out


def univ_rows():
    out = []
    for p in sorted((HERE / "univariata").glob("*.dat")):
        cert, x = read_univariate(p)
        d = sc.descriptives({"x": x}).iloc[0]
        out.append((p.stem, {"media": lre(d["Media"], cert["mean"]), "DS": lre(d["DS"], cert["sd"])}))
    return out


def norris_rows():
    cert, x, y = read_norris(HERE / "lineare" / "Norris.dat")
    f = sc.fit_curve(x, y, "Retta (regressione lineare)")
    est = {"pendenza": f.params[0], "intercetta": f.params[1], "ES pend.": f.se[0], "ES int.": f.se[1],
           "DS residua": f.syx, "R²": f.r2, "SS residua": f.ss}
    c = {"pendenza": cert["b1"], "intercetta": cert["b0"], "ES pend.": cert["se_b1"], "ES int.": cert["se_b0"],
         "DS residua": cert["rsd"], "R²": cert["r2"], "SS residua": cert["ss_res"]}
    return [("Norris", {k: lre(est[k], c[k]) for k in est})]


def nonlinear_rows():
    out = []
    for p in sorted((HERE / "nonlineare").glob("*.dat")):
        cert, x, y = read_nonlinear(p)
        f = NONLINEAR_MODELS[p.stem]
        for s in ("start1", "start2"):
            t0 = time.time()
            try:
                popt, se, ss, df = sc.least_squares_core(f, x, y, cert[s])
                r = {"param. (min)": min(lre(a, b) for a, b in zip(popt, cert["params"])),
                     "ES (min)": min(lre(a, b) for a, b in zip(se, cert["se"])),
                     "SS residua": lre(ss, cert["rss"])}
            except Exception as e:  # noqa: BLE001
                r = {"param. (min)": 0.0, "ES (min)": 0.0, "SS residua": 0.0, "errore": str(e)[:60]}
            r["s"] = round(time.time() - t0, 2)
            out.append((f"{p.stem} ({'start 1' if s == 'start1' else 'start 2'})", r))
    return out


if __name__ == "__main__":
    for title, rows in [("ANOVA a una via", anova_rows()), ("Statistica univariata", univ_rows()),
                        ("Regressione lineare", norris_rows()), ("Regressione non lineare", nonlinear_rows())]:
        print(f"\n### {title}")
        for name, r in rows:
            base = name.split(" ")[0]
            print(f"{name:22s} [{LEVEL.get(base, '?'):5s}] " + "  ".join(
                f"{k}={v:.1f}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()))
