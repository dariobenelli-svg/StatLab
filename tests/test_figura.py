"""Figure a più pannelli: disposizione, ridisegno fedele dei grafici, lettere ed etichette del volcano."""
import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plots as pl  # noqa: E402
import stats_core as sc  # noqa: E402

rng = np.random.default_rng(3)


def _panel(fig, span=1, title=None):
    fn, a, kw = fig._statlab_recipe
    return dict(fn=fn, args=copy.deepcopy(a), kw=copy.deepcopy(kw), span=span, title=title)


def _volcano(n=400, k=12):
    v = pd.DataFrame({"Nome": [f"G{i:03d}" for i in range(n)], "log2FC": rng.normal(0, 1, n),
                      "P": rng.uniform(0.2, 1, n)})
    v.loc[:k, "log2FC"] = rng.choice([-2.5, 2.5], k + 1)
    v.loc[:k, "P"] = 1e-5                       # molti punti alla stessa altezza: caso difficile
    v["P aggiustato (BH)"] = sc.bh_adjust(v.P.to_numpy())
    return sc.classify_volcano(v, 1, 0.05, True)


def test_disposizione_a_flusso():
    place, rows = pl.layout_panels([1, 1, 2, 1, 3], 2)
    assert place == [(0, 0, 1), (0, 1, 1), (1, 0, 2), (2, 0, 1), (3, 0, 2)]   # ampiezza limitata a 2
    assert rows == 4
    assert pl.layout_panels([], 3) == ([], 0)


def test_ricetta_registrata_solo_per_figure_autonome():
    f = pl.column_plot({"A": [1, 2, 3], "B": [2, 3, 4]}, ylabel="Y")
    assert f._statlab_recipe[0] == "column_plot"
    fig = pl.compose([_panel(f)], 8.5, 1, 6, 8)
    assert not hasattr(fig, "_statlab_recipe")


def test_pannello_uguale_al_grafico_originale():
    g = {"Ctrl": rng.normal(10, 1, 6), "Trt": rng.normal(13, 1, 6)}
    f = pl.column_plot(g, "Punti (media ± errore)", comparisons=[("Ctrl", "Trt", 0.003)], ylabel="Livello")
    ax0 = f.axes[0]
    fig = pl.compose([_panel(f)], 10, 1, 8, 12)
    ax1 = [a for a in fig.get_axes()][0]
    # stessi dati disegnati: stesse coordinate dei punti e stesse scritte
    y0 = np.sort(np.concatenate([c.get_offsets()[:, 1] for c in ax0.collections if len(c.get_offsets())]))
    y1 = np.sort(np.concatenate([c.get_offsets()[:, 1] for c in ax1.collections if len(c.get_offsets())]))
    assert np.allclose(y0, y1)
    assert {t.get_text() for t in ax0.texts} == {t.get_text() for t in ax1.texts}
    assert ax1.get_ylabel() == "Livello"


def test_tutti_i_tipi_di_grafico_e_lettere():
    g = {"A": rng.normal(5, 1, 5), "B": rng.normal(6, 1, 5), "C": rng.normal(7, 1, 5)}
    x = np.array([1, 3, 10, 30, 100.])
    curves = {"WT": {"t": np.array([0, 5, 10.]), "S": np.array([1, .7, .4]), "censor_t": np.array([7.]),
                     "censor_S": np.array([.7])}}
    d = pd.DataFrame({"A": pd.Categorical(np.repeat(["t0", "t1"], 6)),
                      "B": pd.Categorical(np.tile(np.repeat(["WT", "KO"], 3), 2)), "Y": rng.normal(5, 1, 12)})
    cells = pd.DataFrame({"C": pd.Categorical(np.repeat(["Ctrl", "Trt"], 60)),
                          "R": pd.Categorical(np.tile(np.repeat(["E1", "E2", "E3"], 20), 2)),
                          "Y": rng.normal(3, 1, 120)})
    summ = cells.groupby(["C", "R"], observed=True).Y.mean().rename("Riepilogo").reset_index()
    figs = [pl.column_plot(g), pl.xy_plot([{"name": "s", "x": x, "Y": rng.normal(5, 1, (5, 3)), "color": "#0072B2"}]),
            pl.km_plot(curves), pl.correlation_plot(x, x * 2 + 1), pl.volcano_plot(_volcano(), labels=["G001"]),
            pl.grouped_plot(d, "Tempo", "Genotipo"), pl.superplot(cells, summ)]
    panels = [_panel(f) for f in figs]
    panels[4]["span"] = 2
    fig = pl.compose(panels, 17.4, 3, 6, 7, "(a), (b), (c)")
    sups = [sf._suptitle.get_text() for sf in fig.subfigs]
    assert sups == ["(a)", "(b)", "(c)", "(d)", "(e)", "(f)", "(g)"]
    for sf in fig.subfigs:                       # nessun pannello sostituito dal messaggio di errore
        assert not any("non disegnabile" in t.get_text() for a in sf.axes for t in a.texts)
    w, h = fig.get_size_inches()
    assert w * 2.54 == pytest.approx(17.4) and h * 2.54 == pytest.approx(3 * 6)
    svg = pl.fig_bytes(fig, "svg").decode()
    assert "<text" in svg                        # testo modificabile


def test_titolo_modificato_e_pannello_rotto():
    f = pl.column_plot({"A": [1, 2, 3]}, title="Vecchio")
    p = _panel(f, title="Nuovo")
    bad = dict(fn="column_plot", args=({"A": []},), kw={}, span=1, title=None)
    fig = pl.compose([p, bad], 12, 2, 6, 8)
    assert fig.subfigs[0].axes[0].get_title() == "Nuovo"
    assert any("non disegnabile" in t.get_text() for t in fig.subfigs[1].axes[0].texts)


@pytest.mark.parametrize("size", [(12, 10), (7, 6)])
def test_volcano_nessuna_etichetta_persa_e_nessuna_sovrapposizione(size):
    v = _volcano()
    want = list(v.Nome[:12])
    f = pl.volcano_plot(v, labels=want, size_cm=size)
    ax = f.axes[0]
    names = [t.get_text() for t in ax.texts]
    assert sorted(names) == sorted(want)
    if size == (12, 10):
        f.canvas.draw()
        r = f.canvas.get_renderer()
        from matplotlib.text import Text      # solo la scritta, senza la linea di richiamo
        bbs = [Text.get_window_extent(t, r) for t in ax.texts]
        assert not any(bbs[i].overlaps(bbs[j]) for i in range(len(bbs)) for j in range(i + 1, len(bbs)))


# ------------------------------------------------------------------ carattere dei grafici

def test_carattere_scelto_nei_file_esportati():
    import re
    import plots as pl
    g = {"Controllo": np.array([1.0, 2, 3]), "Trattato": np.array([2.0, 3, 4])}
    try:
        for nome in ["Arial", "Times New Roman"]:
            usato = pl.set_font(nome)
            assert usato in [nome, *pl.FONTS[nome], "DejaVu Sans", "DejaVu Serif"]
            fig = pl.column_plot(g, ylabel="log₂ fold change", title="R²")
            svg = pl.fig_bytes(fig, "svg").decode()
            famiglie = re.findall(r"font-family:\s*'([^']+)'", svg)
            assert famiglie and all(f == usato for f in famiglie), famiglie
            pdf = pl.fig_bytes(fig, "pdf")
            assert usato.replace(" ", "").encode() in pdf.replace(b" ", b"")
    finally:
        pl.set_font(pl.DEFAULT_FONT)


def test_carattere_non_installato_usa_un_alternativa():
    import plots as pl
    try:
        assert pl.set_font("Un carattere che non esiste") == "DejaVu Sans"
        assert pl.set_font("Times New Roman") in ["Times New Roman", *pl.FONTS["Times New Roman"], "DejaVu Serif"]
    finally:
        pl.set_font(pl.DEFAULT_FONT)


def test_menu_del_carattere_nell_app():
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    import plots as pl
    app = str(Path(__file__).resolve().parents[1] / "app.py")
    at = AppTest.from_file(app, default_timeout=60)
    at.session_state["proj_lang"] = "it"
    at.session_state["nav"] = "🔢 Colonne"
    at.run()
    at.button(key="col_b6").click().run()
    at.selectbox(key="col_font").set_value("Times New Roman").run()
    assert not at.exception, at.exception
    import matplotlib.pyplot as plt
    assert plt.rcParams["font.family"][0] in ["Times New Roman", *pl.FONTS["Times New Roman"], "DejaVu Serif"]
    at.selectbox(key="col_font").set_value("Altro carattere installato…").run()
    at.text_input(key="col_fontname").input("Carattere Inesistente").run()
    assert not at.exception, at.exception
    assert any("non è installato" in c.value for c in at.caption)
    # aggiunta alla figura e figura composta con il proprio carattere
    at.selectbox(key="col_font").set_value("Arial").run()
    [b for b in at.button if str(b.key).endswith("_dl_add")][0].click().run()
    at.session_state["nav"] = "🖼️ Figura"
    at.run()
    assert not at.exception, at.exception
    at.selectbox(key="fig_font").set_value("Georgia").run()
    assert not at.exception, at.exception
    assert plt.rcParams["font.family"][0] in ["Georgia", *pl.FONTS["Georgia"], "DejaVu Serif"]
    pl.set_font(pl.DEFAULT_FONT)
