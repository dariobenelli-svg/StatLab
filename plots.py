"""StatLab, grafici in stile pubblicazione (matplotlib)."""
from __future__ import annotations

import functools
import inspect
import io
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import stats_core as sc  # noqa: E402
from i18n import t as tr  # noqa: E402

plt.rcParams.update({
    "svg.fonttype": "none",       # testo modificabile in Illustrator / Inkscape
    "pdf.fonttype": 42,
    "axes.unicode_minus": False,
    "mathtext.default": "regular",  # pedici e apici con lo stesso carattere del testo
})

# Caratteri proposti per i grafici. Per ognuno, le alternative con le stesse metriche da usare se il
# carattere non è installato (Liberation e Carlito sono metricamente compatibili con Arial, Times e Calibri).
FONTS = {
    "Arial": ["Liberation Sans", "Arimo", "Helvetica"],
    "Helvetica": ["Helvetica Neue", "Arial", "Liberation Sans"],
    "Calibri": ["Carlito"],
    "Verdana": [],
    "Times New Roman": ["Times", "Liberation Serif", "Tinos"],
    "Georgia": ["Gelasio"],
}
SERIF = {"Times New Roman", "Georgia"}
DEFAULT_FONT = "Arial"


def available_fonts() -> set:
    from matplotlib import font_manager
    return {f.name for f in font_manager.fontManager.ttflist}


def set_font(name: str) -> str:
    """Imposta il carattere di tutti i testi dei grafici (compresi pedici e apici) e restituisce il carattere
    effettivamente usato: quello scelto se è installato, altrimenti un'alternativa equivalente."""
    name = (name or DEFAULT_FONT).strip()
    have = available_fonts()
    generic = "DejaVu Serif" if name in SERIF else "DejaVu Sans"
    used = next((f for f in [name, *FONTS.get(name, [])] if f in have), generic)
    plt.rcParams.update({
        "font.family": [used, generic],
        "mathtext.fontset": "custom",
        "mathtext.rm": used,
        "mathtext.it": f"{used}:italic",
        "mathtext.bf": f"{used}:bold",
        "mathtext.sf": used,
        "mathtext.cal": used,
        "mathtext.tt": used,
    })
    return used


_SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


def _mt(s):
    """Pedici e apici Unicode (log₂, R²) come testo matematico di matplotlib: non dipendono dalla
    presenza di quei caratteri nel font (Arial sul Mac può non averli)."""
    import re
    if not s or not re.search("[₀-₉⁰¹²³⁴-⁹⁻]", s):
        return s
    s = re.sub("[₀-₉]+", lambda m: "$_{" + m.group(0).translate(_SUB) + "}$", s)
    return re.sub("[⁰¹²³⁴-⁹⁻]+", lambda m: "$^{" + m.group(0).translate(_SUP) + "}$", s)

PALETTES = {
    "Okabe-Ito (adatta ai daltonici)": ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7",
                                        "#56B4E9", "#F0E442", "#000000"],
    "Scala di grigi": ["#FFFFFF", "#BFBFBF", "#808080", "#404040", "#E0E0E0", "#A0A0A0",
                       "#606060", "#202020"],
    "Blu e arancio": ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3", "#937860",
                      "#DA8BC3", "#8C8C8C"],
    "Pastello": ["#8DD3C7", "#FFFFB3", "#BEBADA", "#FB8072", "#80B1D3", "#FDB462",
                 "#B3DE69", "#FCCDE5"],
}

CM = 1 / 2.54


def _canvas(size_cm, ax):
    """Crea una figura propria oppure disegna in un pannello di una figura composta."""
    if ax is None:
        fig, ax = plt.subplots(figsize=(size_cm[0] * CM, size_cm[1] * CM))
        return fig, ax, True
    return ax.figure, ax, False


def _root(ax):
    try:
        return ax.get_figure(root=True)
    except TypeError:                      # matplotlib < 3.10
        f = ax.figure
        while getattr(f, "_parent", None) is not None:
            f = f._parent
        return f


def _recipe(fn):
    """Annota sulla figura come è stata disegnata, così può essere ridisegnata in un pannello."""
    @functools.wraps(fn)
    def wrapper(*args, **kw):
        fig = fn(*args, **kw)
        if kw.get("ax") is None:
            fig._statlab_recipe = (fn.__name__, args, kw)
        return fig
    return wrapper


def palette(name, n):
    p = PALETTES[name]
    return [p[i % len(p)] for i in range(n)]


def _style(ax, fs, lw=1.2):
    ax.set_xlabel(_mt(ax.get_xlabel()))
    ax.set_ylabel(_mt(ax.get_ylabel()))
    ax.set_title(_mt(ax.get_title()))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_linewidth(lw)
    ax.tick_params(width=lw, labelsize=fs, direction="out", length=4)


def _darker(c, f=0.55):
    from matplotlib.colors import to_rgb
    r, g, b = to_rgb(c)
    if r + g + b > 2.7:  # bianco: punti neri
        return "#000000"
    return (r * f, g * f, b * f)


def _jitter(n, width, seed=0):
    if n <= 1:
        return np.zeros(n)
    rng = np.random.default_rng(seed)
    return rng.uniform(-width, width, n)


def swarm(values, y_per_pt, x_per_pt, point_size, max_half):
    """Disposizione «a sciame» (beeswarm): ogni punto è affiancato agli altri senza sovrapporsi.
    Restituisce gli scostamenti orizzontali in unità dei dati, nello stesso ordine dei valori."""
    v = np.asarray(values, float)
    n = len(v)
    if n <= 1:
        return np.zeros(n)
    d = math.sqrt(point_size) * 1.05          # diametro del punto in punti tipografici
    ypt = v / y_per_pt                         # coordinate verticali in punti
    order = np.argsort(v, kind="stable")
    placed_x, placed_y = [], []
    out = np.zeros(n)
    for idx in order:
        y = ypt[idx]
        near = [(px, py) for px, py in zip(placed_x, placed_y) if abs(py - y) < d]
        k = 0
        while True:
            cands = [0.0] if k == 0 else [k * d * 0.5, -k * d * 0.5]
            ok = None
            for cx in cands:
                if all((cx - px) ** 2 + (y - py) ** 2 >= d * d for px, py in near):
                    ok = cx
                    break
            if ok is not None:
                break
            k += 1
        placed_x.append(ok)
        placed_y.append(y)
        out[idx] = ok * x_per_pt
    w = np.max(np.abs(out))
    if w > max_half > 0:                       # troppi punti: si comprime per restare nella colonna
        out *= max_half / w
    return out


def _scales(size_cm, n_x_units, yspan):
    ax_w = size_cm[0] * CM * 72 * 0.78
    ax_h = size_cm[1] * CM * 72 * 0.72
    return yspan / ax_h, n_x_units / ax_w


def _label(p, style):
    return sc.stars(p) if style == "Asterischi" else (
        "P " + sc.fmt_p(p) if sc.fmt_p(p)[0] in "<>" else "P = " + sc.fmt_p(p))


def _brackets(ax, pos, comps, top, yr, style, fs, only_sig, ylog):
    comps = [c for c in comps if c[0] in pos and c[1] in pos and np.isfinite(c[2])]
    if only_sig:
        comps = [c for c in comps if c[2] < sc.ALPHA]
    comps.sort(key=lambda c: (abs(pos[c[0]] - pos[c[1]]), min(pos[c[0]], pos[c[1]])))
    levels = []
    ymax = top
    for c in comps:
        x1, x2 = sorted((pos[c[0]], pos[c[1]]))
        lev = 0
        while any(not (x2 < a - 0.05 or x1 > b + 0.05) for a, b, L in levels if L == lev):
            lev += 1
        levels.append((x1, x2, lev))
        if ylog:
            y = top * (1.18 ** (lev + 1))
            h = y * 0.03
        else:
            y = top + yr * (0.07 + 0.15 * lev)
            h = yr * 0.03
        ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], lw=1, c="k", clip_on=False)
        ax.text((x1 + x2) / 2, y + h, _label(c[2], style), ha="center", va="bottom",
                fontsize=fs * (0.95 if style == "Asterischi" else 0.75))
        ymax = max(ymax, (y + h) * (1.08 if ylog else 1) + (0 if ylog else yr * 0.08))
    return ymax


@_recipe
def column_plot(groups: dict, kind="Barre + punti", error="DS", colors=None, ylabel="",
                title="", comparisons=(), sig_style="Asterischi", only_sig=False, ylog=False,
                size_cm=(10, 8), fs=12, point_size=30, paired=None, show_sig=True,
                ymin=None, ymax=None, xrot=0, marks=None, hline=None, center="Media", spread="Sciame (come Prism)", ax=None):
    names = list(groups)
    k = len(names)
    colors = colors or palette("Okabe-Ito (adatta ai daltonici)", k)
    fig, ax, own = _canvas(size_cm, ax)
    pos = {n: i for i, n in enumerate(names)}
    width = 0.6
    tops = []
    xs_pts = {}
    allv0 = np.concatenate([np.asarray(groups[n], float) for n in names])
    yspan0 = float(np.ptp(allv0)) * 1.4 or 1.0
    y_pp, x_pp = _scales(size_cm, k + 0.2, yspan0)
    for i, n in enumerate(names):
        v = np.asarray(groups[n], float)
        m = v.mean()
        e = sc.error_value(v, error)
        col = colors[i]
        half = width * (0.45 if kind.startswith("Punti") else 0.38)
        if paired is not None:
            jit = np.zeros(len(v))
        elif spread.startswith("Sciame"):
            jit = swarm(v, y_pp, x_pp, point_size * (0.7 if kind in ("Box plot", "Violino") else 1), half)
        else:
            jit = _jitter(len(v), width * 0.25, i)
        xs_pts[n] = i + jit
        if kind in ("Barre + punti", "Barre"):
            ax.bar(i, m, width, color=col, edgecolor="black", linewidth=1.2, zorder=1)
            if e > 0:
                ax.errorbar(i, m, yerr=[[0], [e]] if m >= 0 else [[e], [0]], fmt="none",
                            ecolor="black", elinewidth=1.2, capsize=6, capthick=1.2, zorder=2)
            if kind == "Barre + punti":
                ax.scatter(i + jit, v, s=point_size, facecolor="white" if _darker(col) == "#000000" else _darker(col),
                           edgecolor="black", linewidth=0.8, zorder=3)
            tops.append(max(m + e, v.max() if kind == "Barre + punti" else m + e))
        elif kind.startswith("Punti"):
            ax.scatter(i + jit, v, s=point_size, facecolor=col, edgecolor="black", linewidth=0.8, zorder=3)
            if center == "Mediana":
                c = float(np.median(v))
                lo_e, hi_e = (c - np.percentile(v, 25), np.percentile(v, 75) - c) if len(v) > 1 else (0, 0)
            else:
                c, lo_e, hi_e = m, e, e
            ax.plot([i - width * 0.4, i + width * 0.4], [c, c], c="black", lw=1.8, zorder=4)
            if hi_e > 0 or lo_e > 0:
                ax.errorbar(i, c, yerr=[[lo_e], [hi_e]], fmt="none", ecolor="black", elinewidth=1.2, capsize=5,
                            capthick=1.2, zorder=4)
            tops.append(max(c + hi_e, v.max()))
        elif kind == "Box plot":
            bp = ax.boxplot([v], positions=[i], widths=width * 0.8, patch_artist=True,
                            showfliers=False, whis=(0, 100))
            for b in bp["boxes"]:
                b.set(facecolor=col, edgecolor="black", linewidth=1.2)
            for part in ("whiskers", "caps", "medians"):
                for l in bp[part]:
                    l.set(color="black", linewidth=1.2)
            ax.scatter(i + jit, v, s=point_size * 0.7, facecolor="white", edgecolor="black",
                       linewidth=0.7, zorder=3)
            tops.append(v.max())
        elif kind == "Violino":
            if len(v) > 1 and np.ptp(v) > 0:
                vp = ax.violinplot([v], positions=[i], widths=width, showextrema=False)
                for b in vp["bodies"]:
                    b.set(facecolor=col, edgecolor="black", linewidth=1, alpha=0.9)
            q1, med, q3 = np.percentile(v, [25, 50, 75])
            ax.plot([i, i], [q1, q3], c="black", lw=1.2, ls="--")
            ax.plot([i - 0.15, i + 0.15], [med, med], c="black", lw=2)
            ax.scatter(i + jit * 0.6, v, s=point_size * 0.6, facecolor="white", edgecolor="black",
                       linewidth=0.6, zorder=3)
            tops.append(v.max())
    if paired is not None:
        M = paired[names].to_numpy(float)
        for row in M:
            ax.plot(range(k), row, c="#777777", lw=0.8, zorder=2)
    ax.set_xticks(range(k))
    ax.set_xticklabels(names, rotation=xrot, ha="right" if xrot else "center")
    ax.set_xlim(-0.6, k - 0.4)
    if ylog:
        ax.set_yscale("log")
    allv = np.concatenate([np.asarray(groups[n], float) for n in names])
    lo = 0 if (kind.startswith("Barre") and allv.min() >= 0 and not ylog) else None
    top = max(tops) if tops else float(np.nanmax(allv)) if tops else 1
    bottom = lo if lo is not None else (allv.min() if not ylog else allv[allv > 0].min())
    yr = top - bottom if top > bottom else abs(top) or 1
    yt = top
    if show_sig and comparisons:
        yt = _brackets(ax, pos, list(comparisons), top, yr, sig_style, fs, only_sig, ylog)
    if show_sig and marks:
        for i, n in enumerate(names):
            if n in marks and np.isfinite(marks[n]) and not (only_sig and marks[n] >= sc.ALPHA):
                ax.text(i, tops[i] + (yr * 0.04 if not ylog else 0), _label(marks[n], sig_style),
                        ha="center", va="bottom", fontsize=fs * (0.95 if sig_style == "Asterischi" else 0.7))
        yt = max(yt, top + yr * 0.15)
    if hline is not None:
        ax.axhline(hline, ls="--", lw=1, c="#555555", zorder=0)
    if not ylog:
        ax.set_ylim(bottom=lo if lo is not None else bottom - yr * 0.08, top=max(yt, top + yr * 0.05))
    if ymin is not None or ymax is not None:
        ax.set_ylim(bottom=ymin, top=ymax)
    ax.set_ylabel(ylabel, fontsize=fs + 1)
    if title:
        ax.set_title(title, fontsize=fs + 2, fontweight="bold")
    _style(ax, fs)
    if own:
        fig.tight_layout()
    return fig


@_recipe
def grouped_plot(d, col_a, col_b, kind="Barre + punti", error="DS", colors=None, ylabel="",
                 title="", comparisons=(), sig_style="Asterischi", only_sig=False, size_cm=(12, 8),
                 fs=12, point_size=25, legend=True, ylog=False, show_sig=True, xrot=0, ax=None):
    """d: DataFrame con colonne A, B (categoriche) e Y."""
    la, lb = list(d.A.cat.categories), list(d.B.cat.categories)
    nb = len(lb)
    colors = colors or palette("Okabe-Ito (adatta ai daltonici)", nb)
    fig, ax, own = _canvas(size_cm, ax)
    w = 0.8 / nb
    pos, tops = {}, []
    for i, a in enumerate(la):
        for j, b in enumerate(lb):
            x = i + (j - (nb - 1) / 2) * w
            pos[(a, b)] = x
            v = d[(d.A == a) & (d.B == b)].Y.to_numpy(float)
            if not len(v):
                continue
            m, e = v.mean(), sc.error_value(v, error)
            col = colors[j]
            lab = b if i == 0 else None
            y_pp, x_pp = _scales(size_cm, len(la) + 0.2, float(np.ptp(d.Y.to_numpy(float))) * 1.4 or 1.0)
            jit = swarm(v, y_pp, x_pp, point_size, w * 0.4)
            if kind.startswith("Linee"):
                tops.append(m + e)
                continue
            if kind.startswith("Barre"):
                ax.bar(x, m, w * 0.9, color=col, edgecolor="black", linewidth=1.1, label=lab, zorder=1)
                if e > 0:
                    ax.errorbar(x, m, yerr=[[0], [e]] if m >= 0 else [[e], [0]], fmt="none",
                                ecolor="black", elinewidth=1.1, capsize=4, capthick=1.1, zorder=2)
                if kind == "Barre + punti":
                    ax.scatter(x + jit, v, s=point_size,
                               facecolor="white" if _darker(col) == "#000000" else _darker(col),
                               edgecolor="black", linewidth=0.7, zorder=3)
                tops.append(max(m + e, v.max() if kind == "Barre + punti" else m + e))
            else:
                ax.scatter(x + jit, v, s=point_size, facecolor=col, edgecolor="black",
                           linewidth=0.7, zorder=3, label=lab)
                ax.plot([x - w * 0.3, x + w * 0.3], [m, m], c="black", lw=1.6, zorder=4)
                if e > 0:
                    ax.errorbar(x, m, yerr=e, fmt="none", ecolor="black", elinewidth=1.1,
                                capsize=4, zorder=4)
                tops.append(max(m + e, v.max()))
    if kind.startswith("Linee"):
        pos = {}
        for j, bl in enumerate(lb):
            xs, ms, es = [], [], []
            for i, a in enumerate(la):
                v = d[(d.A == a) & (d.B == bl)].Y.to_numpy(float)
                if len(v):
                    xs.append(i); ms.append(v.mean()); es.append(sc.error_value(v, error))
                    pos[(a, bl)] = i
            col = colors[j]
            edge = "black"
            ax.errorbar(xs, ms, yerr=es if error != "Nessuna" else None, fmt="-" + MARKERS[j % len(MARKERS)],
                        color="black" if pl_is_white(col) else col, mfc=col, mec=edge, ms=7, lw=1.8,
                        elinewidth=1.1, capsize=4, label=bl, zorder=3)
        # confronti tra serie nello stesso punto: asterisco sopra il punto (come in Prism)
        same = [c for c in comparisons if pos.get(c[0]) is not None and pos.get(c[0]) == pos.get(c[1])]
        comparisons = [c for c in comparisons if pos.get(c[0]) != pos.get(c[1])]
        if show_sig and same:
            ally = d.Y.to_numpy(float)
            span = float(np.nanmax(ally) - np.nanmin(ally)) or 1.0
            stack = {}
            for c1, c2, p in same:
                if only_sig and p >= sc.ALPHA:
                    continue
                xi = pos[c1]
                hi = max(d[(d.A == c[0]) & (d.B == c[1])].Y.mean() + sc.error_value(
                    d[(d.A == c[0]) & (d.B == c[1])].Y.to_numpy(float), error) for c in (c1, c2))
                k = stack.get(xi, 0)
                stack[xi] = k + 1
                lab = _label(p, sig_style) + ("" if len(lb) == 2 else f" ({c1[1]} vs {c2[1]})")
                ax.text(xi, hi + span * (0.05 + 0.08 * k), lab, ha="center", va="bottom",
                        fontsize=fs * (0.9 if sig_style == "Asterischi" and len(lb) == 2 else 0.6))
                tops.append(hi + span * (0.13 + 0.08 * k))
    ax.set_xticks(range(len(la)))
    ax.set_xticklabels(la, rotation=xrot, ha="right" if xrot else "center")
    if ylog:
        ax.set_yscale("log")
    allv = d.Y.to_numpy(float)
    lo = 0 if (kind.startswith("Barre") and allv.min() >= 0 and not ylog) else None
    top = max(tops) if tops else float(np.nanmax(allv))
    bottom = lo if lo is not None else allv.min()
    yr = (top - bottom) or 1
    yt = top
    if show_sig and comparisons:
        yt = _brackets(ax, pos, list(comparisons), top, yr, sig_style, fs * 0.9, only_sig, ylog)
    if not ylog:
        ax.set_ylim(bottom=lo if lo is not None else bottom - yr * 0.08, top=max(yt, top + yr * 0.05))
    ax.set_ylabel(ylabel, fontsize=fs + 1)
    ax.set_xlabel(col_a, fontsize=fs + 1)
    if title:
        ax.set_title(title, fontsize=fs + 2, fontweight="bold")
    if legend:
        ax.legend(title=col_b, frameon=False, fontsize=fs * 0.9, title_fontsize=fs * 0.9,
                  bbox_to_anchor=(1.0, 1.0), loc="upper left")
    _style(ax, fs)
    if own:
        fig.tight_layout()
    return fig


MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]


def pl_is_white(c):
    from matplotlib.colors import to_rgb
    return sum(to_rgb(c)) > 2.85


@_recipe
def xy_plot(series, xlog=False, error="DS", show_reps=False, xlabel="", ylabel="", title="",
            size_cm=(11, 8), fs=12, point_size=35, legend=True, ax=None):
    """series: lista di dict con name, x (n), Y (n x r), color, curve_x, curve_y."""
    fig, ax, own = _canvas(size_cm, ax)
    for i, s in enumerate(series):
        x, Y = np.asarray(s["x"], float), np.asarray(s["Y"], float)
        col, mk = s.get("color", "k"), MARKERS[i % len(MARKERS)]
        if show_reps or Y.shape[1] == 1:
            for j in range(Y.shape[1]):
                ok = np.isfinite(Y[:, j])
                ax.scatter(x[ok], Y[ok, j], s=point_size, marker=mk, facecolor=col, edgecolor="black",
                           linewidth=0.7, zorder=3, label=s["name"] if j == 0 else None)
        else:
            mean = np.array([np.nanmean(r) if np.isfinite(r).any() else np.nan for r in Y])
            err = np.array([sc.error_value(r[np.isfinite(r)], error) for r in Y])
            ok = np.isfinite(mean)
            ax.errorbar(x[ok], mean[ok], yerr=err[ok] if error != "Nessuna" else None, fmt=mk,
                        ms=np.sqrt(point_size), mfc=col, mec="black", mew=0.7, ecolor="black",
                        elinewidth=1, capsize=3, zorder=3, label=s["name"])
        if s.get("curve_x") is not None:
            ax.plot(s["curve_x"], s["curve_y"], c=col if col.upper() != "#FFFFFF" else "k", lw=1.8, zorder=2)
    if xlog:
        ax.set_xscale("log")
    ax.set_xlabel(xlabel, fontsize=fs + 1)
    ax.set_ylabel(ylabel, fontsize=fs + 1)
    if title:
        ax.set_title(title, fontsize=fs + 2, fontweight="bold")
    if legend and len(series) > 1:
        ax.legend(frameon=False, fontsize=fs * 0.9)
    _style(ax, fs)
    if own:
        fig.tight_layout()
    return fig


@_recipe
def km_plot(curves: dict, colors=None, xlabel="Tempo", ylabel="Sopravvivenza (%)", title="",
            percent=True, show_censor=True, size_cm=(11, 8), fs=12, legend=True, p_text=None, ax=None):
    fig, ax, own = _canvas(size_cm, ax)
    colors = colors or palette("Okabe-Ito (adatta ai daltonici)", len(curves))
    f = 100 if percent else 1
    tmax = 0
    colors = ["#000000" if str(c).upper() == "#FFFFFF" else c for c in colors]
    for (name, c), col in zip(curves.items(), colors):
        t, S = c["t"], c["S"]
        last = max(t.max(), c["censor_t"].max() if len(c["censor_t"]) else 0)
        tmax = max(tmax, last)
        tt = np.r_[t, last]
        ss = np.r_[S, S[-1]]
        ax.step(tt, ss * f, where="post", c=col, lw=2, label=name)
        if show_censor and len(c["censor_t"]):
            ax.scatter(c["censor_t"], c["censor_S"] * f, marker="|", s=80, c=[col], linewidths=1.5, zorder=3)
    ax.set_ylim(-0.02 * f, 1.05 * f)
    ax.set_xlim(left=0, right=tmax * 1.03 if tmax else 1)
    ax.set_xlabel(xlabel, fontsize=fs + 1)
    ax.set_ylabel(ylabel, fontsize=fs + 1)
    if title:
        ax.set_title(title, fontsize=fs + 2, fontweight="bold")
    if p_text:
        ax.text(0.97, 0.97, p_text, transform=ax.transAxes, ha="right", va="top", fontsize=fs * 0.9)
    if legend:
        ax.legend(frameon=False, fontsize=fs * 0.9, bbox_to_anchor=(1.0, 1.0), loc="upper left")
    _style(ax, fs)
    if own:
        fig.tight_layout()
    return fig


def fig_bytes(fig, fmt="png", dpi=300) -> bytes:
    buf = io.BytesIO()
    kw = {"pil_kwargs": {"compression": "tiff_lzw"}} if fmt == "tiff" else {}
    fig.savefig(buf, format=fmt, dpi=dpi, bbox_inches="tight", facecolor="white", **kw)
    return buf.getvalue()


@_recipe
def correlation_plot(x, y, band=None, color="#0072B2", xlabel="", ylabel="", title="", text=None,
                     size_cm=(10, 9), fs=12, point_size=35, show_line=True, ax=None):
    fig, ax, own = _canvas(size_cm, ax)
    if show_line and band is not None:
        xs, yh, lo, hi = band
        ax.fill_between(xs, lo, hi, color="#999999", alpha=0.25, lw=0, zorder=1)
        ax.plot(xs, yh, c="black", lw=1.6, zorder=2)
    ax.scatter(x, y, s=point_size, facecolor=color, edgecolor="black", linewidth=0.7, zorder=3)
    ax.set_xlabel(xlabel, fontsize=fs + 1)
    ax.set_ylabel(ylabel, fontsize=fs + 1)
    if title:
        ax.set_title(title, fontsize=fs + 2, fontweight="bold")
    if text:
        ax.text(0.03, 0.97, text, transform=ax.transAxes, ha="left", va="top", fontsize=fs * 0.9)
    _style(ax, fs)
    if own:
        fig.tight_layout()
    return fig


@_recipe
def volcano_plot(v, fc_thr=1.0, p_thr=0.05, use_adj=True, labels=(), colors=None, xlabel="log₂ fold change",
                 title="", size_cm=(12, 10), fs=12, point_size=14, show_counts=True, ax=None):
    colors = colors or {"Aumentato": "#D55E00", "Diminuito": "#0072B2", "Non significativo": "#BBBBBB"}
    pc = v["P aggiustato (BH)"] if use_adj else v["P"]
    with np.errstate(divide="ignore"):
        yv = -np.log10(pc.clip(lower=1e-300))
    fig, ax, own = _canvas(size_cm, ax)
    for cat in ["Non significativo", "Diminuito", "Aumentato"]:
        m = (v.Esito == cat).to_numpy()
        ax.scatter(v.log2FC[m], yv[m], s=point_size, c=colors[cat], edgecolors="none",
                   alpha=0.8 if cat != "Non significativo" else 0.5, zorder=3 if cat != "Non significativo" else 2,
                   label=f"{tr(cat)} ({int(m.sum())})" if show_counts else tr(cat))
    ax.axhline(-np.log10(p_thr), ls="--", c="#555555", lw=0.9, zorder=1)
    for s_ in (-1, 1):
        ax.axvline(s_ * fc_thr, ls="--", c="#555555", lw=0.9, zorder=1)
    # etichette: posizionamento con controllo dell'ingombro reale delle scritte
    lim = (float(np.nanmax(np.abs(v.log2FC[np.isfinite(v.log2FC)]))) if np.isfinite(v.log2FC).any() else 1) * 1.1
    ymax = float(np.nanmax(yv[np.isfinite(yv)])) if np.isfinite(yv).any() else 1
    ax.set_xlim(-lim, lim)
    ax.set_ylim(bottom=0, top=ymax * 1.4 + 0.1)
    ax.set_xlabel(xlabel, fontsize=fs + 1)
    ax.set_ylabel(tr("−log₁₀ P aggiustato") if use_adj else "−log₁₀ P", fontsize=fs + 1)
    if title:
        ax.set_title(title, fontsize=fs + 2, fontweight="bold")
    ax.legend(frameon=False, fontsize=fs * 0.75, loc="upper left", bbox_to_anchor=(1.0, 1.0),
              markerscale=1.5, handletextpad=0.2)
    _style(ax, fs)
    if own:
        fig.tight_layout()
    lab = v[v.Nome.isin(list(labels))].copy()
    lab["_y"] = yv[lab.index]
    lab = lab[np.isfinite(lab.log2FC) & np.isfinite(lab._y)].sort_values("_y", ascending=False)
    place_labels(ax, [(str(r.Nome), float(r.log2FC), float(r._y)) for _, r in lab.iterrows()], fs * 0.65)
    return fig


def place_labels(ax, items, fontsize):
    """Etichette con linea di richiamo, senza sovrapposizioni tra loro e dentro gli assi.
    Si cerca la posizione libera più vicina al punto; se non c'è, si sceglie quella meno affollata:
    un'etichetta richiesta non viene mai omessa."""
    from matplotlib.transforms import Bbox
    if not items:
        return
    root = _root(ax)
    root.canvas.draw()
    renderer = root.canvas.get_renderer()
    k = root.dpi / 72.0
    axbox = ax.get_window_extent(renderer)
    pts = ax.transData.transform([(x, y) for _, x, y in items])
    # i punti etichettati sono ostacoli anche per le scritte degli altri
    r = 4 * k
    boxes = [Bbox.from_extents(px - r, py - r, px + r, py + r) for px, py in pts]
    cands = sorted(((dx, dy) for dy in list(range(8, 130, 10)) + list(range(-14, -90, -10))
                    for dx in range(-160, 161, 12)), key=lambda c: (abs(c[0]) + abs(c[1]) * 1.3 + (40 if c[1] < 0 else 0)))
    for (name, x, y), (px, py) in zip(items, pts):
        t = ax.text(0, 0, name, fontsize=fontsize)
        e = t.get_window_extent(renderer)
        t.remove()
        w, h = e.width * 1.15, e.height * 1.25
        best, best_cost = None, None
        for dx, dy in cands:
            cx, by = px + dx * k, py + dy * k
            bb = Bbox.from_extents(cx - w / 2, by, cx + w / 2, by + h)
            if not (axbox.x0 <= bb.x0 and bb.x1 <= axbox.x1 and axbox.y0 <= bb.y0 and bb.y1 <= axbox.y1):
                continue
            over = sum(max(0, min(bb.x1, o.x1) - max(bb.x0, o.x0)) * max(0, min(bb.y1, o.y1) - max(bb.y0, o.y0))
                       for o in boxes)
            if over == 0:
                best = (dx, dy, bb)
                break
            if best_cost is None or over < best_cost:
                best, best_cost = (dx, dy, bb), over
        if best is None:
            best = (0, 8, Bbox.from_extents(px - w / 2, py + 8 * k, px + w / 2, py + 8 * k + h))
        dx, dy, bb = best
        boxes.append(bb)
        ax.annotate(name, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=fontsize, ha="center",
                    va="bottom", zorder=5, annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", lw=0.5, color="#444444", shrinkA=0, shrinkB=2))


REP_MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*", "h", "<"]


@_recipe
def superplot(d, summary, paired=False, error="DS", rep_colors=None, ylabel="", title="", comparisons=(),
              sig_style="Asterischi", only_sig=False, size_cm=(11, 9), fs=12, point_size=10, show_sig=True,
              legend=True, xrot=0, cell_alpha=0.55, ax=None):
    """d: dati per cellula (C, R, Y); summary: riepilogo per replica (C, R, Riepilogo)."""
    conds = list(d.C.cat.categories)
    reps = list(d.R.cat.categories)
    nr = len(reps)
    rep_colors = rep_colors or palette("Okabe-Ito (adatta ai daltonici)", nr)
    rep_colors = ["#000000" if pl_is_white(c) else c for c in rep_colors]
    cmap = dict(zip(reps, rep_colors))
    mmap = {r: REP_MARKERS[i % len(REP_MARKERS)] for i, r in enumerate(reps)}
    fig, ax, own = _canvas(size_cm, ax)
    yspan = float(np.ptp(d.Y.to_numpy(float))) * 1.3 or 1.0
    y_pp, x_pp = _scales(size_cm, len(conds) + 0.2, yspan)
    tops = []
    for i, c in enumerate(conds):
        sub = d[d.C == c]
        v = sub.Y.to_numpy(float)
        off = swarm(v, y_pp, x_pp, point_size, 0.38)
        cols = [cmap[r] for r in sub.R]
        ax.scatter(i + off, v, s=point_size, c=cols, alpha=cell_alpha, linewidths=0, zorder=2)
        sc_ = summary[summary.C == c]
        k = len(sc_)
        for j, (_, row) in enumerate(sc_.iterrows()):
            ox = (j - (k - 1) / 2) * min(0.08, 0.5 / max(k, 1))
            ax.scatter(i + ox, row.Riepilogo, s=110 * (fs / 12) ** 2, marker=mmap[row.R], c=cmap[row.R], edgecolors="black",
                       linewidths=1.1, zorder=5, label=str(row.R) if i == 0 else None)
        vals = sc_.Riepilogo.to_numpy(float)
        m = vals.mean()
        e = sc.error_value(vals, error)
        ax.plot([i - 0.3, i + 0.3], [m, m], c="black", lw=2, zorder=6)
        if e > 0:
            ax.errorbar(i, m, yerr=e, fmt="none", ecolor="black", elinewidth=1.4, capsize=7, capthick=1.4, zorder=6)
        tops.append(max(v.max(), m + e))
    if paired:
        wide = summary.assign(C=summary.C.astype(str), R=summary.R.astype(str)) \
            .pivot(index="R", columns="C", values="Riepilogo")[[str(c) for c in conds]]
        for r, row in wide.iterrows():
            ax.plot(range(len(conds)), row.to_numpy(float), c=cmap.get(r, "#777777"), lw=1, alpha=0.8, zorder=4)
    ax.set_xticks(range(len(conds)))
    ax.set_xticklabels(conds, rotation=xrot, ha="right" if xrot else "center")
    ax.set_xlim(-0.6, len(conds) - 0.4)
    top = max(tops)
    bottom = float(d.Y.min())
    yr = (top - bottom) or 1.0
    yt = top
    if show_sig and comparisons:
        yt = _brackets(ax, {c: i for i, c in enumerate(conds)}, list(comparisons), top, yr, sig_style, fs,
                       only_sig, False)
    ax.set_ylim(bottom=bottom - yr * 0.06, top=max(yt, top + yr * 0.05))
    ax.set_ylabel(ylabel, fontsize=fs + 1)
    if title:
        ax.set_title(title, fontsize=fs + 2, fontweight="bold")
    if legend:
        ax.legend(title=tr("Replica biologica"), frameon=False, fontsize=fs * 0.8, title_fontsize=fs * 0.8,
                  bbox_to_anchor=(1.0, 1.0), loc="upper left")
    _style(ax, fs)
    if own:
        fig.tight_layout()
    return fig


# ---------------------------------------------------------------- figure a più pannelli
LETTER_STYLES = {"A, B, C": lambda i: chr(65 + i), "a, b, c": lambda i: chr(97 + i),
                 "(a), (b), (c)": lambda i: f"({chr(97 + i)})", "Nessuna": lambda i: ""}
FIG_WIDTHS = {"Una colonna (8,5 cm)": 8.5, "Una colonna e mezza (11,4 cm)": 11.4,
              "Due colonne (17,4 cm)": 17.4, "Personalizzata": None}


def layout_panels(spans, ncols):
    """Disposizione a flusso: i pannelli riempiono le righe da sinistra a destra.
    Restituisce [(riga, colonna, ampiezza)] e il numero di righe."""
    out, r, c = [], 0, 0
    for s in spans:
        s = min(max(1, int(s)), ncols)
        if c + s > ncols:
            r, c = r + 1, 0
        out.append((r, c, s))
        c += s
    return out, (r + 1 if out else 0)


def panel_call(panel, ax, size_cm, fs):
    """Ridisegna un grafico registrato dentro l'asse indicato, con dimensioni e testo uniformi."""
    fn = globals()[panel["fn"]].__wrapped__
    ba = inspect.signature(fn).bind(*panel["args"], **panel["kw"])
    ba.apply_defaults()
    old_fs = ba.arguments.get("fs") or 12
    ba.arguments.update(ax=ax, size_cm=size_cm, fs=fs)
    if "point_size" in ba.arguments and ba.arguments["point_size"]:
        ba.arguments["point_size"] = ba.arguments["point_size"] * fs / old_fs
    if panel.get("title") is not None and "title" in ba.arguments:
        ba.arguments["title"] = panel["title"]
    fn(*ba.args, **ba.kwargs)


def compose(panels, width_cm=17.4, ncols=2, row_h_cm=7.0, fs=8, letters="A, B, C", letter_size=None):
    """panels: lista di dict con fn, args, kw, span (colonne occupate) e title (facoltativo)."""
    place, nrows = layout_panels([p.get("span", 1) for p in panels], ncols)
    fig = plt.figure(figsize=(width_cm * CM, max(nrows, 1) * row_h_cm * CM), layout="constrained")
    if not panels:
        return fig
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.04, wspace=0.02, hspace=0.02)
    gs = fig.add_gridspec(nrows, ncols)
    lab = LETTER_STYLES.get(letters, LETTER_STYLES["A, B, C"])
    axes = []
    for i, (p, (r, c, s)) in enumerate(zip(panels, place)):
        sf = fig.add_subfigure(gs[r, c:c + s])
        ax = sf.add_subplot()
        try:
            panel_call(p, ax, (width_cm * s / ncols, row_h_cm), fs)
        except Exception as e:                  # un pannello rotto non deve bloccare gli altri
            ax.clear()
            ax.axis("off")
            ax.text(0.5, 0.5, tr("Pannello non disegnabile:") + f"\n{e}", ha="center", va="center", fontsize=fs,
                    transform=ax.transAxes, wrap=True)
        if lab(i):
            sf.suptitle(lab(i), x=0.0, ha="left", fontsize=letter_size or fs + 3, fontweight="bold")
        axes.append(ax)
    # le etichette del volcano si sistemano guardando l'ingombro reale: si ridisegnano a impaginazione fatta
    redo = [(p, ax, s) for p, ax, (r, c, s) in zip(panels, axes, place) if p["fn"] == "volcano_plot"]
    if redo:
        fig.canvas.draw()
        for p, ax, s in redo:
            ax.clear()
            try:
                panel_call(p, ax, (width_cm * s / ncols, row_h_cm), fs)
            except Exception:
                pass
    return fig


set_font(DEFAULT_FONT)


MARKERS = ["o", "s", "^", "v", "D", "<", ">", "p", "h", "*", "X", "P"]


@_recipe
def ratio_plot(ratios: dict, ylabel="", title="", color="#D55E00", size_cm=(9, 9), fs=12, point_size=40,
               ax=None):
    """Un punto per soggetto o esperimento con il rapporto tra due condizioni, per ogni livello dell'altro
    fattore; media geometrica con intervallo di confidenza al 95%, linea a 1 e quanti punti stanno sopra 1.
    Lo stesso soggetto ha lo stesso simbolo in tutti i livelli."""
    from scipy import stats as _st
    fig, ax, own = _canvas(size_cm, ax)
    subjects = list(dict.fromkeys(s for r in ratios.values() for s in r.index))
    mk = {s: MARKERS[i % len(MARKERS)] for i, s in enumerate(subjects)}
    ax.set_yscale("log")
    ax.axhline(1, color="#555555", lw=1, ls="--", zorder=1)
    allv = np.concatenate([r.to_numpy(float) for r in ratios.values()]) if ratios else np.array([1.0])
    top = float(np.nanmax(allv))
    for i, (lev, r) in enumerate(ratios.items()):
        v = r.to_numpy(float)
        xs = i - 0.12 + _jitter(len(v), 0.16, seed=i)
        for x, y, s in zip(xs, v, r.index):
            ax.scatter(x, y, s=point_size, marker=mk[s], facecolor="white", edgecolor="black", linewidth=0.9,
                       zorder=3)
        lv = np.log(v)
        gm = float(np.exp(lv.mean()))
        if len(v) >= 2:
            h = float(_st.t.ppf(0.975, len(v) - 1) * lv.std(ddof=1) / np.sqrt(len(v)))
            lo, hi = float(np.exp(lv.mean() - h)), float(np.exp(lv.mean() + h))
            ax.errorbar(i + 0.22, gm, yerr=[[gm - lo], [hi - gm]], fmt="none", ecolor=color, elinewidth=1.8,
                        capsize=5, zorder=4)
        ax.hlines(gm, i + 0.12, i + 0.32, color=color, lw=2.2, zorder=5)
        up = int((v > 1).sum())
        ax.text(i, top * 1.35, f"{gm:.3g}×\n{up}/{len(v)} > 1", ha="center", va="bottom", fontsize=fs * 0.8)
    ax.set_xticks(range(len(ratios)))
    ax.set_xticklabels(list(ratios), fontsize=fs)
    ax.set_xlim(-0.6, len(ratios) - 0.4)
    lo_all = float(np.nanmin(allv))
    ax.set_ylim(min(lo_all, 1) / 1.5, max(top, 1) * 2.6)
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
    y0, y1 = ax.get_ylim()
    cand = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]
    ticks = [c for c in cand if y0 <= c <= y1]
    if len(ticks) > 7:
        ticks = ticks[::2] if 1 in ticks[::2] else ticks[1::2]
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:g}"))
    ax.set_ylabel(ylabel, fontsize=fs + 1)
    if title:
        ax.set_title(title, fontsize=fs + 2, fontweight="bold")
    _style(ax, fs)
    if own:
        fig.tight_layout()
    return fig


@_recipe
def forest_plot(rows, log=True, xlabel="", title="", sig_color="#D55E00", ns_color="#888888", size_cm=(16, 9),
                fs=11, show_values=True, ax=None):
    """Un effetto per riga, con il suo intervallo di confidenza. rows: [{"label", "est", "lo", "hi", "p",
    "sep"}]: «sep» traccia una linea sopra la riga (per separare, per esempio, la differenza tra due effetti).
    In scala logaritmica la linea di riferimento è 1 (nessun effetto), altrimenti 0."""
    fig, ax, own = _canvas(size_cm, ax)
    ref = 1.0 if log else 0.0
    n = len(rows)
    ys = list(range(n))[::-1]
    for y, r in zip(ys, rows):
        sig = r.get("p") is not None and r["p"] < 0.05
        col = sig_color if sig else ns_color
        ax.plot([r["lo"], r["hi"]], [y, y], color=col, lw=2.2, solid_capstyle="butt", zorder=3)
        ax.plot(r["est"], y, "o", color=col, ms=7, zorder=4)
        if r.get("sep"):
            ax.axhline(y + 0.5, color="#CCCCCC", lw=0.8, zorder=1)
    ax.axvline(ref, color="#555555", ls="--", lw=1, zorder=2)
    ax.set_yticks(ys)
    ax.set_yticklabels([r["label"] for r in rows], fontsize=fs)
    ax.set_ylim(-0.7, n - 0.3)
    lo = min(min(r["lo"] for r in rows), ref)
    hi = max(max(r["hi"] for r in rows), ref)
    if log:
        ax.set_xscale("log")
        lo, hi = lo / 1.4, hi * 1.4
        from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
        cand = [0.001, 0.003, 0.01, 0.03, 0.1, 0.25, 0.5, 1, 2, 4, 10, 30, 100, 300, 1000, 3000, 10000]
        ticks = [c for c in cand if lo <= c <= hi]
        ax.xaxis.set_major_locator(FixedLocator(ticks))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    else:
        pad = 0.08 * (hi - lo or 1)
        lo, hi = lo - pad, hi + pad
    ax.set_xlim(lo, hi)
    if show_values:
        for y, r in zip(ys, rows):
            p = r.get("p")
            est = f"{r['est']:.3g}×" if log else f"{r['est']:.3g}"
            pt = "" if p is None else ("   P < 0.001" if p < 0.001 else f"   P = {p:.3f}")
            ax.annotate(est + pt, xy=(1.01, y), xycoords=("axes fraction", "data"), va="center", ha="left",
                        fontsize=fs * 0.85)
    ax.set_xlabel(xlabel, fontsize=fs + 1)
    if title:
        ax.set_title(title, fontsize=fs + 2, fontweight="bold", loc="left")
    _style(ax, fs)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    if own:
        fig.tight_layout()
    return fig
