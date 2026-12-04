"""
StatLab: analisi statistiche e grafici per il laboratorio, in stile GraphPad Prism.
Avvio:  streamlit run app.py
"""
from __future__ import annotations

import copy
import io
import re
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

from i18n import t, tdf, tx
import i18n
import plots as pl

i18n.add_patterns(["{x} (le righe)", "{x} (le colonne)", "Livelli di {b} entro ogni {a}", "Parametri {n}",
                   "Bontà {n}"])
import guided
import plan as planmod
import datetime as _dt
import json
import interpret as ip
import project
import stats_core as sc

st.set_page_config(page_title="StatLab", page_icon="📊", layout="wide")


def _install_option_guard():
    """Se una scelta ricordata (menu, selezione multipla, opzioni) non esiste più fra le opzioni,
    per esempio dopo aver incollato dati con colonne diverse, si torna alla scelta predefinita."""
    from streamlit.delta_generator import DeltaGenerator as DG

    def make(orig, multi):
        def guarded(*args, **kw):
            key = kw.get("key")
            opts = kw.get("options")
            # posizione delle opzioni: (label, options, ...) oppure (self, label, options, ...)
            pos = 2 if (args and isinstance(args[0], DG)) else 1
            if opts is None and len(args) > pos:
                opts = args[pos]
            if key is not None and opts is not None and key in st.session_state:
                o = list(opts)
                v = st.session_state[key]
                ok = all(x in o for x in v) if multi and isinstance(v, (list, tuple)) else (v in o)
                if not ok:
                    del st.session_state[key]
            return orig(*args, **kw)
        return guarded

    if not getattr(DG, "_statlab_guard", False):
        for name, multi in (("selectbox", False), ("multiselect", True), ("radio", False)):
            setattr(DG, name, make(getattr(DG, name), multi))
        DG._statlab_guard = True
    if not getattr(st, "_statlab_guard", False):
        for name, multi in (("selectbox", False), ("multiselect", True), ("radio", False)):
            setattr(st, name, make(getattr(st, name), multi))
        st._statlab_guard = True


_install_option_guard()

st.markdown("""
<style>
.block-container {padding-top: 1.6rem; padding-bottom: 2rem;}
div[data-testid="stMetricValue"] {font-size: 1.6rem;}
pre code {tab-size: 16; -moz-tab-size: 16;}
.statlab-test {background:#eef4fb;border-left:4px solid #0072B2;padding:.6rem .9rem;border-radius:4px;margin:.4rem 0 .8rem 0;}
</style>""", unsafe_allow_html=True)

ERRORS = ["DS", "ES (SEM)", "IC 95%", "Nessuna"]

# =============================================================== dati di esempio

EX_COL = pd.DataFrame({
    "Controllo": [1.02, 0.95, 1.10, 0.88, 1.05, 0.97],
    "Trattamento A": [1.45, 1.62, 1.38, 1.55, 1.71, np.nan],
    "Trattamento B": [2.10, 1.95, 2.32, 2.05, 2.40, 2.18],
    "Trattamento C": [1.20, 1.08, 1.31, 1.15, 1.02, 1.25],
})

_conc = [0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000]
_r = np.random.default_rng(7)
_y1 = 5 + 90 / (1 + 10 ** ((np.log10(20) - np.log10(_conc)) * 1.1))
_y2 = 5 + 90 / (1 + 10 ** ((np.log10(120) - np.log10(_conc)) * 1.1))
EX_XY = pd.DataFrame({"Concentrazione (nM)": _conc})
for i in range(3):
    EX_XY[f"Controllo {i + 1}"] = np.round(_y1 + _r.normal(0, 4, len(_conc)), 1)
for i in range(3):
    EX_XY[f"Trattato {i + 1}"] = np.round(_y2 + _r.normal(0, 4, len(_conc)), 1)

_rows = []
for e in range(1, 5):
    _exp = _r.normal(0, 0.12)
    for _tp, eff in [("0 h", 0), ("24 h", 1), ("48 h", 2)]:
        for linea, k in [("WT", 1.0), ("KO", 0.45)]:
            _rows.append((f"Esp {e}", _tp, linea, round(1 + eff * k + _exp + _r.normal(0, 0.08), 3)))
EX_TW = pd.DataFrame(_rows, columns=["Esperimento", "Tempo", "Genotipo", "Valore (u.a.)"])
EX_TWW = EX_TW.assign(_c=EX_TW["Genotipo"] + " " + EX_TW["Esperimento"].str.replace("Esp ", "")) \
    .pivot(index="Tempo", columns="_c", values="Valore (u.a.)").reset_index()
EX_TWW.columns.name = None
EX_TWW = EX_TWW[["Tempo"] + [f"{l} {i}" for l in ("WT", "KO") for i in range(1, 5)]]

_n = 18
EX_SV = pd.DataFrame({
    "Giorni": np.r_[_r.exponential(25, _n), _r.exponential(55, _n)].round(0) + 1,
    "Evento (1=sì, 0=censurato)": (_r.uniform(size=2 * _n) < 0.8).astype(int),
    "Gruppo": ["Controllo"] * _n + ["Trattamento"] * _n,
})

_n_c = 16
_x_c = np.round(_r.uniform(0.5, 4, _n_c), 2)
EX_CORR = pd.DataFrame({"Misura X (u.a.)": _x_c,
                        "Misura Y (u.a.)": np.round(0.3 + 0.8 * _x_c + _r.normal(0, 0.45, _n_c), 2)})

_np_ = 1500
_base = _r.normal(20, 2, _np_)
_eff = np.zeros(_np_)
_eff[:60] = _r.normal(1.8, 0.5, 60)
_eff[60:110] = _r.normal(-1.6, 0.5, 50)
EX_VOL = pd.DataFrame({"Gene": [f"G{i:04d}" for i in range(1, _np_ + 1)]})
for _i in range(3):
    EX_VOL[f"Controllo {_i + 1}"] = np.round(2 ** (_base + _r.normal(0, 0.2, _np_)), 0)
for _i in range(3):
    EX_VOL[f"Trattato {_i + 1}"] = np.round(2 ** (_base + _eff + _r.normal(0, 0.2, _np_)), 0)

_rows_sp = []
for _e in range(3):
    _b = _r.normal(0, 0.25)
    for _c, _eff in [("Controllo", 0), ("Trattamento A", 0.5), ("Trattamento B", 0.15)]:
        for _v in _r.lognormal(1 + _eff + _b, 0.35, 40):
            _rows_sp.append((_c, f"Esp {_e + 1}", round(float(_v), 3)))
EX_SP = pd.DataFrame(_rows_sp, columns=["Condizione", "Esperimento", "Intensità per cellula (u.a.)"])

# =============================================================== input dati


def _read_any(obj, name: str) -> pd.DataFrame:
    if name.lower().endswith((".xlsx", ".xlsm")):
        return pd.read_excel(obj, dtype=object)
    return pd.read_csv(obj, sep=None, engine="python", dtype=str)


def _parse_paste(text: str) -> pd.DataFrame:
    text = text.strip("\n")
    sep = "\t" if "\t" in text else (";" if ";" in text else ",")
    return pd.read_csv(io.StringIO(text), sep=sep, dtype=str, engine="python")


def _clean_loaded(df: pd.DataFrame, numeric: bool = True) -> pd.DataFrame:
    """Tabella importata: nomi delle colonne puliti e righe vuote tolte. I valori restano come sono
    stati scritti: la conversione in numeri avviene dopo, con le segnalazioni (vedi _read_table)."""
    df = _as_text(df)
    df.columns = [str(c).strip() or f"Colonna {i + 1}" for i, c in enumerate(df.columns)]
    filled = df.apply(lambda c: c.fillna("").str.strip() != "")
    return df[filled.any(axis=1)].reset_index(drop=True)


def _fmt_cell(v):
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return pd.NA
    if isinstance(v, (bool, np.bool_)):
        return "1" if v else "0"
    if isinstance(v, (int, float, np.integer, np.floating)):
        return f"{float(v):.15g}" if np.isfinite(v) else pd.NA
    return str(v)


def _as_text(df: pd.DataFrame) -> pd.DataFrame:
    """La tabella modificabile contiene sempre testo: così quello che l'utente scrive o incolla arriva
    intatto (una cella numerica della griglia leggerebbe «12,5» come 125) e la lettura dei numeri
    avviene in un solo punto, con le segnalazioni."""
    out = pd.DataFrame(index=df.index)
    for c in df.columns:
        out[c] = pd.Series([_fmt_cell(v) for v in df[c].tolist()], index=df.index, dtype="string")
    return out


_ISSUE_TEXT = {
    "text": "Colonna «{c}»: celle escluse dall'analisi perché non contengono un numero: {cells}.",
    "censored": "Colonna «{c}»: valori sotto o sopra un limite di rilevazione, esclusi dall'analisi: {cells}. "
                "Escluderli può distorcere il risultato: decidi come trattarli e scrivi un numero.",
    "excel": "Colonna «{c}»: errori di Excel, esclusi dall'analisi: {cells}. Correggi la formula nel foglio di "
             "partenza.",
    "percent": "Colonna «{c}»: valori con il simbolo %, esclusi dall'analisi: {cells}. Togli il simbolo e scrivi "
               "solo il numero.",
    "missing": "Colonna «{c}»: celle che indicano un valore mancante, trattate come vuote: {cells}.",
}


def _cells(issues, limit=5):
    shown = [t("riga {r} «{v}»", r=p.row + 1, v=p.text) for p in issues[:limit]]
    more = len(issues) - limit
    return ", ".join(shown) + (t(" e altre {k}", k=more) if more > 0 else "")


def _read_table(raw: pd.DataFrame, numeric: bool):
    """Converte la tabella scritta dall'utente e prepara le segnalazioni.

    Una colonna diventa numerica se la sezione richiede numeri o se almeno l'80% delle celle piene è un
    numero; le segnalazioni riguardano le colonne in cui almeno metà delle celle è un numero (le altre
    sono etichette, come i nomi dei gruppi)."""
    out, notes = pd.DataFrame(index=raw.index), []
    for c in raw.columns:
        vals, issues = sc.parse_numbers(raw[c])
        bad = sum(1 for p in issues if p.kind != "ambiguous")
        n = int(vals.notna().sum()) + bad
        share = vals.notna().sum() / n if n else 0.0
        if numeric or (n and share >= 0.8):
            out[c] = vals
        else:
            out[c] = raw[c].astype("string")
        if not issues or not (numeric or share >= 0.5):
            continue
        for kind in ("text", "censored", "excel", "percent", "missing"):
            sel = [p for p in issues if p.kind == kind]
            if sel:
                notes.append(("info" if kind == "missing" else "warning",
                              t(_ISSUE_TEXT[kind], c=c, cells=_cells(sel))))
        amb = [p for p in issues if p.kind == "ambiguous"]
        if amb:
            notes.append(("warning", t("Colonna «{c}»: valori che si possono leggere in due modi: {cells}. StatLab li "
                                       "legge come decimali («{v}» = {a}); se intendevi le migliaia ({b}), scrivili "
                                       "senza separatore.", c=c, cells=_cells(amb), v=amb[0].text,
                                       a=sc.fmt(amb[0].value), b=f"{amb[0].alt:.0f}")))
    return out, notes


_INPUT_WARNED = {"on": False}


def _set_base(key, df):
    df = _as_text(df.reset_index(drop=True))
    st.session_state[f"{key}_base"] = df
    st.session_state[f"{key}_current"] = df      # altrimenti al giro successivo tornerebbe la tabella precedente
    st.session_state[f"{key}_ver"] = st.session_state.get(f"{key}_ver", 0) + 1


# intestazioni neutre delle tabelle vuote, sezione per sezione (nessun dato all'avvio)
BLANK = {"col": ["Gruppo A", "Gruppo B", "Gruppo C"],
         "xy": ["X", "Y1", "Y2", "Y3"],
         "tww": ["Righe", "Gruppo A 1", "Gruppo A 2", "Gruppo A 3", "Gruppo B 1", "Gruppo B 2", "Gruppo B 3"],
         "tw": ["Fattore A", "Fattore B", "Valore"],
         "sp": ["Condizione", "Replica biologica", "Valore"],
         "co": ["X", "Y"],
         "vo": ["Nome", "Controllo 1", "Controllo 2", "Controllo 3", "Trattato 1", "Trattato 2", "Trattato 3"],
         "sv": ["Tempo", "Evento (1/0)", "Gruppo"]}


def _blank(key, numeric, rows=12):
    cols = [t(c) for c in BLANK[key]]
    return pd.DataFrame({c: pd.Series([np.nan] * rows, dtype=float) if numeric
                         else pd.Series([pd.NA] * rows, dtype="string") for c in cols})


def _has_data(df):
    if df is None or df.shape[1] == 0:
        return False
    return bool(df.apply(lambda c: c.notna() & (c.astype("string").fillna("").str.strip() != "")).any().any())


# celle vuote senza la scritta «None» (parametro disponibile nelle versioni recenti di Streamlit)
import inspect as _inspect  # noqa: E402
_NO_NONE = {"placeholder": ""} if "placeholder" in _inspect.signature(st.data_editor).parameters else {}


def _stop_if_empty(df, *tabs):
    """Con la tabella vuota le schede di analisi e grafico mostrano solo un invito a inserire i dati."""
    if _has_data(df):
        return False
    for tab in tabs:
        with tab:
            st.info(t("Inserisci prima i dati nella scheda 📋 Dati (oppure carica l'esempio)."))
    return True


def data_block(key: str, example: pd.DataFrame, numeric: bool, hint: str) -> pd.DataFrame:
    example = tdf(example)       # esempio con nomi e gruppi nella lingua scelta
    if f"{key}_base" not in st.session_state:
        _set_base(key, _blank(key, numeric))       # all'avvio la tabella è vuota
    st.caption(hint)
    empty = not _has_data(st.session_state.get(f"{key}_current", st.session_state[f"{key}_base"]))
    if empty:
        a, b = st.columns([3, 1.2], vertical_alignment="center")
        a.info(t("La tabella è vuota: scrivi o incolla i tuoi dati qui sotto, oppure importali da Excel/CSV. "
                 "Per provare il programma puoi caricare un esempio."))
        if b.button(t("📋 Carica l'esempio"), key=f"{key}_b6", width="stretch"):
            _set_base(key, example.copy())
            st.rerun()
    with st.expander(t("📥 Importa da Excel/CSV, incolla o cambia le colonne"), expanded=empty):
        c1, c2 = st.columns(2)
        up = c1.file_uploader(t("Carica un file Excel (.xlsx) o CSV"), type=["xlsx", "xlsm", "csv", "txt"],
                              key=f"{key}_up")
        pasted = c2.text_area(t("Oppure incolla qui un blocco copiato da Excel, riga delle intestazioni inclusa"),
                              key=f"{key}_paste", height=130)
        c2.caption(t("Dopo aver incollato, fai clic fuori dal riquadro e premi «Usa i dati incollati»: così arrivano "
                     "anche le intestazioni. Incollando direttamente nella tabella qui sotto entrano solo i valori."))
        b1, b2, b3, b4 = st.columns(4)
        if b1.button(t("Usa il file caricato"), disabled=up is None, key=f"{key}_b1", width="stretch"):
            try:
                _set_base(key, _clean_loaded(_read_any(up, up.name), numeric))
                st.rerun()
            except Exception as e:  # noqa: BLE001
                st.error(t("Non riesco a leggere il file: {e}", e=e))
        if b2.button(t("Usa i dati incollati"), disabled=not pasted.strip(), key=f"{key}_b2",
                     width="stretch"):
            try:
                _set_base(key, _clean_loaded(_parse_paste(pasted), numeric))
                st.rerun()
            except Exception as e:  # noqa: BLE001
                st.error(t("Non riesco a interpretare il testo incollato: {e}", e=e))
        if b3.button(t("Carica l'esempio"), key=f"{key}_b3", width="stretch"):
            _set_base(key, example.copy())
            st.rerun()
        if b4.button(t("Svuota la tabella"), key=f"{key}_b4", width="stretch"):
            cur = st.session_state[f"{key}_base"]
            empty = pd.DataFrame({c: pd.Series([np.nan] * 8, dtype=float) if numeric
                                  else pd.Series([pd.NA] * 8, dtype="string") for c in cur.columns})
            _set_base(key, empty)
            st.rerun()
        cur_cols = list(st.session_state[f"{key}_base"].columns)
        new_names = st.text_input(t("Nomi delle colonne, separati da punto e virgola (puoi rinominare, "
                                  "aggiungere o togliere colonne)"), "; ".join(cur_cols), key=f"{key}_names")
        if st.button(t("Applica i nomi delle colonne"), key=f"{key}_b5"):
            names = [n.strip() for n in new_names.split(";") if n.strip()]
            if len(set(names)) != len(names):
                st.error(t("Due colonne hanno lo stesso nome."))
            else:
                cur = st.session_state.get(f"{key}_current", st.session_state[f"{key}_base"]).copy()
                out = pd.DataFrame(index=cur.index)
                for i, n in enumerate(names):
                    out[n] = cur.iloc[:, i] if i < cur.shape[1] else (
                        pd.Series(np.nan, index=cur.index, dtype=float) if numeric
                        else pd.Series(pd.NA, index=cur.index, dtype="string"))
                _set_base(key, out)
                st.rerun()
    ed_key = f"{key}_editor_{st.session_state[f'{key}_ver']}"
    if f"{key}_current" in st.session_state and ed_key not in st.session_state:
        cur = st.session_state[f"{key}_current"]
        if not cur.equals(st.session_state[f"{key}_base"]):
            _set_base(key, cur)
    base = st.session_state[f"{key}_base"]
    edited = st.data_editor(base, num_rows="dynamic", width="stretch", height=330,
                            key=f"{key}_editor_{st.session_state[f'{key}_ver']}", **_NO_NONE)
    st.session_state[f"{key}_current"] = edited
    st.caption(t("Puoi scrivere direttamente nelle celle, incollare con Ctrl+V un blocco copiato da Excel "
               "e aggiungere righe in fondo. La virgola decimale va bene."))
    table, notes = _read_table(edited, numeric)
    _INPUT_WARNED["on"] = any(level == "warning" for level, _ in notes)
    for level, msg in notes:
        (st.warning if level == "warning" else st.info)(msg)
    return table


# =============================================================== helper di output


def show_interpretation(lines):
    if not lines:
        return
    with st.container(border=True):
        st.markdown(t("**💡 Interpretazione dei dati**"))
        for s in lines:
            if s == ip.COHEN_NOTE:
                st.caption(s)
            else:
                st.markdown(s)


def _interp(fn, *args, **kw):
    """L'interpretazione non deve mai impedire di vedere i risultati."""
    try:
        return fn(*args, **kw)
    except Exception:  # noqa: BLE001
        return []


def show_result(r: sc.Result, key: str, extra_tables: dict | None = None, interp=None):
    if _HIDE["on"]:
        _hidden_note()
        return
    if _INPUT_WARNED["on"]:
        st.warning(t("Ci sono avvisi sui dati inseriti (celle escluse o lette in modo ambiguo): controllali "
                     "nella scheda 📋 Dati prima di usare questi risultati."))
    st.markdown(f"#### {tx(r.title)}")
    if r.p is not None and np.isfinite(r.p):
        c1, c2 = st.columns([1, 3])
        c1.metric(tx(r.p_label), f"{sc.fmt_p(r.p)}  {sc.stars(r.p)}")
        c2.write("")
        (c2.success if r.p < sc.ALPHA else c2.info)(r.conclusion)
    elif r.conclusion:
        st.info(r.conclusion)
    for n in r.notes:
        st.warning(n)
    for n in r.info:
        st.caption(t("ℹ️ ") + n)
    show_interpretation(interp)
    if r.table is not None:
        st.dataframe(tdf(r.table), hide_index=True, width="stretch")
    for name, df in r.extra.items():
        st.markdown(f"**{tx(name)}**")
        st.dataframe(tdf(df), hide_index=True, width="stretch")
    if r.posthoc is not None:
        st.markdown(t("**Confronti multipli**"))
        st.dataframe(tdf(r.posthoc), hide_index=True, width="stretch")
    tables = {"Risultato": r.table, **r.extra}
    if r.posthoc is not None:
        tables["Confronti multipli"] = r.posthoc
    tables.update(extra_tables or {})
    tables = {tx(k): tdf(v) for k, v in tables.items()}
    if _PLAN["hist"]:
        last = _PLAN["hist"][-1]
        tables[t("Piano")] = pd.DataFrame(planmod.summary_rows(last, tx), columns=[t("Voce"), t("Valore")])
    st.download_button(t("⬇️ Scarica i risultati in Excel"), sc.to_excel(tables),
                       file_name=f"StatLab_{key}.xlsx", key=f"{key}_dlx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def show_checks(checks):
    if not checks:
        return
    with st.container(border=True):
        st.markdown(t("**🛡️ Controlli sul disegno sperimentale**"))
        for level, msg in checks:
            if level == "warning":
                st.warning(msg)
            else:
                st.caption(t("ℹ️ ") + msg)


PANEL_SOURCES = {"colonne": "Colonne", "XY": "XY e curve", "due_vie": "Raggruppate", "superplot": "SuperPlot",
                 "correlazione": "Correlazione", "volcano": "Volcano plot", "sopravvivenza": "Sopravvivenza"}


def _add_panel(fig, key):
    fn, args, kw = fig._statlab_recipe
    panels = st.session_state.setdefault("_panels", [])
    panels.append({"id": uuid.uuid4().hex[:8], "fn": fn, "args": copy.deepcopy(args), "kw": copy.deepcopy(kw),
                   "source": PANEL_SOURCES.get(key, key), "span": 1, "title": None})
    st.toast(t("Aggiunto alla figura a più pannelli come pannello {v0}.", v0=chr(64 + len(panels))), icon="🖼️")


def figure_downloads(fig, key: str, add=True):
    if add and getattr(fig, "_statlab_recipe", None):
        n = len(st.session_state.get("_panels", []))
        a, b = st.columns([1, 2], vertical_alignment="center")
        a.button(t("➕ Aggiungi alla figura"), key=f"{key}_dl_add", on_click=_add_panel, args=(fig, key),
                 width="stretch", help=t("Copia questo grafico, così com'è adesso, nella sezione «Figura» "
                                       "dove puoi comporre più grafici in un'unica figura per l'articolo."))
        b.caption((t("La figura a più pannelli contiene 1 grafico.") if n == 1 else
                   t("La figura a più pannelli contiene {n} grafici.", n=n)) if n else
                  t("Puoi raccogliere più grafici in un'unica figura (sezione 🖼️ Figura)."))
    c = st.columns(4)
    for col, (lab, fmt, dpi, mime) in zip(c, [
        ("PNG 300 dpi", "png", 300, "image/png"), ("TIFF 600 dpi", "tiff", 600, "image/tiff"),
        ("SVG (modificabile)", "svg", 300, "image/svg+xml"), ("PDF (vettoriale)", "pdf", 300, "application/pdf")]):
        col.download_button(t(lab), pl.fig_bytes(fig, fmt, dpi), file_name=f"StatLab_{key}.{fmt}",
                            mime=mime, key=f"{key}_dl_{fmt}", width="stretch")


def color_controls(names, key, default_pal="Okabe-Ito (adatta ai daltonici)"):
    pal = st.selectbox(t("Tavolozza colori"), list(pl.PALETTES), index=list(pl.PALETTES).index(default_pal),
                       key=f"{key}_pal", format_func=t)
    base = pl.palette(pal, len(names))
    cols = []
    with st.expander(t("🎨 Colori dei singoli gruppi")):
        cc = st.columns(min(4, max(1, len(names))))
        for i, n in enumerate(names):
            cols.append(cc[i % len(cc)].color_picker(str(n), base[i], key=f"{key}_c_{pal}_{i}"))
    return cols


OTHER_FONT = "Altro carattere installato…"


def font_control(key, col=None):
    """Menu del carattere dei grafici. Imposta subito il carattere (vale per il grafico disegnato dopo)."""
    col = col or st
    choice = col.selectbox(t("Carattere"), [*pl.FONTS, OTHER_FONT], key=f"{key}_font",
                           format_func=lambda f: t(f) if f == OTHER_FONT else f,
                           help=t("Scegli lo stesso carattere usato nel testo dell'articolo o richiesto dalla "
                                  "rivista (spesso Arial o Helvetica). Vale per tutti i testi del grafico."))
    name = choice
    if choice == OTHER_FONT:
        name = col.text_input(t("Nome del carattere"), "", key=f"{key}_fontname",
                              placeholder="Myriad Pro").strip() or pl.DEFAULT_FONT
    used = pl.set_font(name)
    if used != name:
        col.caption(t("Il carattere «{v0}» non è installato su questo computer: StatLab usa «{v1}».",
                      v0=name, v1=used))
    return used


def common_fig_controls(key, w=10, h=8):
    c1, c2, c3 = st.columns(3)
    width = c1.number_input(t("Larghezza (cm)"), 4.0, 40.0, float(w), 0.5, key=f"{key}_w")
    height = c2.number_input(t("Altezza (cm)"), 4.0, 40.0, float(h), 0.5, key=f"{key}_h")
    fs = c3.number_input(t("Dimensione testo"), 6, 24, 11, key=f"{key}_fs")
    f1, _ = st.columns([2, 1])
    font_control(key, f1)
    return (width, height), fs


def sig_controls(key, has_comps):
    if not has_comps:
        st.caption(t("Nessun confronto disponibile da mostrare sul grafico."))
        return False, "Asterischi", False
    show = st.checkbox(t("Mostra le significatività sul grafico"), True, key=f"{key}_sig")
    style = st.radio(t("Formato"), ["Asterischi", "Valore di P"], key=f"{key}_sigst", disabled=not show,
                     horizontal=True, format_func=t)
    only = st.checkbox(t("Solo i confronti significativi"), True, key=f"{key}_sigonly", disabled=not show)
    return show, style, only


# =============================================================== sezione: colonne


def section_columns():
    t_dati, t_an, t_gr = st.tabs([t("📋 Dati"), t("🧮 Analisi"), t("📈 Grafico")])
    with t_dati:
        df = data_block("col", EX_COL, True,
                        t("Una colonna per gruppo, i valori uno sotto l'altro. I gruppi possono avere "
                        "numerosità diverse. Per dati appaiati ogni riga è lo stesso soggetto o esperimento."))
        if _stop_if_empty(df, t_an, t_gr):
            return
        df_raw = df
        st.markdown(t("##### Normalizzazione"))
        raw_cols = [str(c) for c in df.columns]
        n1, n2, n3 = st.columns([1.2, 1, 1.4])
        nmode = n1.selectbox(t("Trasforma i dati"), sc.NORM_MODES, key="col_nmode",
                             help=t("Per esempio densitometrie di western blot espresse come percentuale "
                                  "o fold change rispetto al controllo."), format_func=t)
        nctrl, nrow = None, False
        if nmode not in ("Nessuna", "log10 dei valori"):
            nctrl = n2.selectbox(t("Gruppo di controllo"), raw_cols, key="col_nctrl")
            nrow = n3.radio(t("Riferimento"), sc.NORM_REF, key="col_nref", format_func=t).startswith("Riga")
    try:
        df_n = sc.normalize_columns(df, nmode, nctrl, nrow)
    except Exception as e:  # noqa: BLE001
        with t_dati:
            st.error(t("Normalizzazione non eseguibile: {e}", e=e))
        df_n = sc.normalize_columns(df, "Nessuna")
        nmode = "Nessuna"
    if nmode != "Nessuna":
        with t_dati:
            with st.expander(t("Vedi i dati normalizzati"), expanded=False):
                st.dataframe(df_n.round(4), hide_index=True, width="stretch")
                st.download_button(t("⬇️ Scarica i dati normalizzati"), sc.to_excel({tx("Normalizzati"): df_n}),
                                   file_name="StatLab_normalizzati.xlsx", key="col_dln")
            if nrow:
                st.info(t("Con la normalizzazione riga per riga il controllo vale esattamente "
                 "{v0} in ogni esperimento e non ha variabilità: per "
                 "confrontare i trattati usa, in Analisi, il «Confronto con un valore teorico».", v0=sc.fmt(sc.theoretical_value(nmode))))
    df = df_n
    groups_all = sc.column_groups(df)
    names_all = list(groups_all)
    result, paired_m = None, None
    marks, hline = {}, None
    with t_an:
        plan_panel("col", df_raw)
        if len(names_all) < 2:
            st.warning(t("Servono almeno due colonne con dei valori."))
            return
        sel = st.multiselect(t("Gruppi da analizzare (l'ordine è quello del grafico)"), names_all,
                             default=names_all, key="col_sel")
        groups = {n: groups_all[n] for n in sel}
        with st.expander(t("📊 Statistica descrittiva e verifica della normalità"), expanded=False):
            desc = sc.descriptives(groups)
            if _HIDE["on"]:                # solo n e normalità: medie e dispersione dopo l'accettazione
                st.caption(t("Medie e deviazioni standard restano nascoste finché il piano non è accettato."))
                keep = [c for c in desc.columns if c in ("Gruppo", "N", "Shapiro-Wilk P", "Normale?")]
                desc = desc[keep]
            st.dataframe(tdf(desc.round(4)), hide_index=True, width="stretch")
            st.caption(t("Shapiro-Wilk: P < 0.05 suggerisce che i dati non seguano una distribuzione "
                       "gaussiana. Con pochi valori (n < 8) il test ha poca potenza: conta anche "
                       "ciò che sai del tipo di misura."))
        if len(groups) < 2:
            st.info(t("Seleziona almeno due gruppi."))
            return
        k = len(groups)
        st.markdown(t("##### Scegli il test"))
        c1, c2, c3 = st.columns(3)
        design = c1.radio(t("Disegno sperimentale"), ["Gruppi indipendenti", "Dati appaiati o misure ripetute",
                                                   "Confronto con un valore teorico"],
                          key="col_design",
                          help=t("Appaiati: stessi soggetti, stesso esperimento ripetuto in parallelo, "
                               "prima e dopo un trattamento. Valore teorico: ogni gruppo confrontato con un "
                               "numero fisso, per esempio 100% o fold change 1."), format_func=t)
        gauss = c2.radio(t("Distribuzione dei dati"),
                         ["Gaussiana (test parametrico)", "Non gaussiana (test non parametrico)"],
                         key="col_gauss", format_func=t)
        param = gauss.startswith("Gauss")
        paired = design.startswith("Dati appaiati")
        vs_value = design.startswith("Confronto con")
        welch, gg = False, True
        if vs_value:
            mu = c3.number_input(t("Valore teorico"), value=float(sc.theoretical_value(nmode)), key=f"col_mu_{nmode}")
            try:
                result = sc.one_sample_tests(groups, mu, param)
                hline = mu
                vv = result.vs_value
                marks = dict(zip(vv.Gruppo, vv.P))
                st.markdown(t("<div class='statlab-test'>Test eseguito: <b>{v0}</b></div>", v0=tx(result.title)),
                            unsafe_allow_html=True)
                show_result(result, "colonne", {"Statistica descrittiva": sc.descriptives(groups)},
                            interp=_interp(ip.columns, result, groups, design, param, None, nmode, mu))
            except Exception as e:  # noqa: BLE001
                st.error(t("Analisi non eseguibile: {e}", e=e))
        if param and not paired and not vs_value:
            welch = c3.radio(t("Varianze"), ["Uguali", "Diverse (correzione di Welch)"],
                             key="col_var", format_func=t).startswith("Diverse")
        if param and paired and k >= 3:
            gg = c3.checkbox(t("Correzione di Geisser-Greenhouse (consigliata)"), True, key="col_gg")
        desc_p = sc.descriptives(groups)["Shapiro-Wilk P"]
        if param and (desc_p < sc.ALPHA).any():
            st.warning(t("Almeno un gruppo non supera il test di normalità: valuta un test non parametrico "
                       "o una trasformazione dei dati (per esempio logaritmica)."))
        control = None
        if vs_value:
            pass
        elif k >= 3:
            if not paired:
                opts = sc.POSTHOC_ORD if (param and not welch) else (sc.POSTHOC_WELCH if param else sc.POSTHOC_KW)
            else:
                opts = sc.POSTHOC_RM if param else ["Dunn (tutti contro tutti)", "Dunn (ognuno contro il controllo)", "Nessuno"]
            cp1, cp2 = st.columns(2)
            posthoc = cp1.selectbox(t("Confronti multipli (post hoc)"), opts, key=f"col_ph_{paired}_{param}_{welch}",
                                    format_func=t)
            if "controllo" in posthoc:
                control = cp2.selectbox(t("Gruppo di controllo"), list(groups), key="col_ctrl")
                if paired:
                    order = [control] + [g for g in groups if g != control]
                    groups = {g: groups[g] for g in order}
        show_checks(sc.design_checks(groups, paired=paired, parametric=param, welch=welch,
                                     rowwise_control=nctrl if nrow else None, vs_value=vs_value))
        try:
            if vs_value:
                raise StopIteration
            if paired:
                paired_m = sc.paired_matrix(df, list(groups))
                dropped = max(len(v) for v in groups.values()) - len(paired_m)
                if dropped > 0:
                    st.info(t("{dropped} righe incomplete sono state escluse dall'analisi appaiata.", dropped=dropped))
            if k == 2:
                (n1, a), (n2, b) = groups.items()
                if paired:
                    result = sc.ttest_paired(paired_m) if param else sc.wilcoxon_paired(paired_m)
                else:
                    result = sc.ttest_unpaired(n1, a, n2, b, welch) if param else sc.mann_whitney(n1, a, n2, b)
            else:
                if paired:
                    result = sc.anova_rm(paired_m, posthoc, gg) if param else sc.friedman(paired_m, posthoc)
                elif param and not welch:
                    result = sc.anova_oneway(groups, posthoc, control)
                elif param:
                    result = sc.welch_anova(groups, posthoc)
                else:
                    result = sc.kruskal(groups, posthoc, control)
        except StopIteration:
            pass
        except Exception as e:  # noqa: BLE001
            st.error(t("Analisi non eseguibile: {e}", e=e))
            result = None
        if result is not None and not vs_value:
            st.markdown(t("<div class='statlab-test'>Test eseguito: <b>{v0}</b></div>", v0=tx(result.title)),
                        unsafe_allow_html=True)
            show_result(result, "colonne", {"Statistica descrittiva": sc.descriptives(groups)},
                        interp=_interp(ip.columns, result, groups, design, param,
                                       paired_m if paired else None, nmode))
    with t_gr:
        if _HIDE["on"]:
            _hidden_note()
            return
        if len(groups_all) < 1:
            return
        names = [n for n in st.session_state.get("col_sel", names_all) if n in groups_all] or names_all
        gsel = {n: groups_all[n] for n in names}
        left, right = st.columns([1, 1.6])
        with left:
            kind = st.selectbox(t("Tipo di grafico"), ["Barre + punti", "Punti singoli (scatter dot plot)", "Box plot",
                                                    "Violino", "Barre"], key="col_kind", format_func=t)
            center = "Media"
            if kind.startswith("Punti"):
                center = st.radio(t("Linea centrale"), ["Media", "Mediana"], key="col_center", horizontal=True,
                                  help=t("Con la mediana le barre mostrano l'intervallo interquartile (25°–75° percentile)."), format_func=t)
            error = st.selectbox(t("Barre di errore"), ERRORS, key="col_err",
                                 disabled=kind in ("Box plot", "Violino") or center == "Mediana", format_func=t)
            if center == "Mediana":
                st.caption(t("Barre: intervallo interquartile."))
            ydef = t({"Percentuale del controllo": "% del controllo", "Fold change rispetto al controllo": "Fold change",
                      "log2 fold change rispetto al controllo": "log₂ fold change",
                      "log10 dei valori": "log₁₀ valore"}.get(nmode, "Valore"))
            ylabel = st.text_input(t("Titolo asse Y"), ydef, key=f"col_ylab_{nmode}")
            title = st.text_input(t("Titolo del grafico"), "", key="col_title")
            colors = color_controls(names, "col")
            comps = result.comparisons if result is not None else []
            show, style, only = sig_controls("col", bool(comps) or bool(marks))
            size, fs = common_fig_controls("col")
            if hline is not None:
                show_h = st.checkbox(t("Linea tratteggiata al valore teorico ({v0})", v0=sc.fmt(hline)), True, key="col_hl")
                hline = hline if show_h else None
            with st.expander(t("Altre opzioni")):
                ylog = st.checkbox(t("Asse Y logaritmico"), key="col_ylog")
                auto_rot = 30 if (len(names) >= 3 and max(len(n) for n in names) > 9) else 0
                xrot = st.slider(t("Rotazione etichette X"), 0, 90, auto_rot, 15, key="col_xrot")
                psize = st.slider(t("Dimensione dei punti"), 5, 120, 30, key="col_ps")
                spread = st.radio(t("Disposizione dei punti"), ["Sciame (come Prism)", "Casuale (jitter)"],
                                  key="col_spread", horizontal=True, format_func=t)
                link = False
                if paired_m is not None:
                    link = st.checkbox(t("Collega i punti appaiati"), True, key="col_link")
                manual = st.checkbox(t("Imposta manualmente i limiti dell'asse Y"), key="col_ylim")
                ymin = ymax = None
                if manual:
                    ymin = st.number_input(t("Y minimo"), value=0.0, key="col_ymin")
                    ymax = st.number_input(t("Y massimo"), value=float(max(v.max() for v in gsel.values()) * 1.3),
                                           key="col_ymax")
        with right:
            g_plot = gsel
            pm = None
            if paired_m is not None and link and set(paired_m.columns) >= set(names):
                pm = paired_m
                g_plot = {n: paired_m[n].to_numpy(float) for n in names}
            fig = pl.column_plot(g_plot, kind, error, colors, ylabel, title, comps, style, only, ylog,
                                 size, fs, psize, pm, show, ymin, ymax, xrot, marks=marks, hline=hline,
                                 center=center, spread=spread)
            st.pyplot(fig, width="content")
            figure_downloads(fig, "colonne")


# =============================================================== sezione: XY


def _series_name(cols):
    n = re.sub(r"[\s_.\-]*(rep|r|#)?\s*\d+$", "", str(cols[0]), flags=re.I).strip()
    return n or str(cols[0])


def section_xy():
    t_dati, t_an, t_gr = st.tabs([t("📋 Dati"), t("🧮 Analisi"), t("📈 Grafico")])
    with t_dati:
        df = data_block("xy", EX_XY, True,
                        t("Prima colonna: X (dose, concentrazione, tempo). Colonne successive: Y. Le repliche "
                        "di una stessa serie stanno in colonne adiacenti (es. Controllo 1, 2, 3, poi Trattato 1, 2, 3)."))
        if _stop_if_empty(df, t_an, t_gr):
            return
    cols = list(df.columns)
    fits, series = {}, []
    with t_an:
        if len(cols) < 2:
            st.warning(t("Servono almeno una colonna X e una colonna Y."))
            return
        c1, c2 = st.columns(2)
        xcol = c1.selectbox(t("Colonna X"), cols, key="xy_x")
        ycols = c2.multiselect(t("Colonne Y"), [c for c in cols if c != xcol],
                               default=[c for c in cols if c != xcol], key="xy_y")
        if not ycols:
            st.info(t("Seleziona almeno una colonna Y."))
            return
        ny = len(ycols)
        divs = [d for d in range(1, ny + 1) if ny % d == 0]
        guess = 3 if 3 in divs else (2 if 2 in divs and ny > 2 else ny)
        c1, c2 = st.columns(2)
        reps = c1.selectbox(t("Repliche per serie"), divs, index=divs.index(guess), key="xy_reps",
                            help=t("Quante colonne Y adiacenti sono repliche della stessa serie."))
        model_key = c2.selectbox(t("Modello"), list(sc.MODELS), index=1, key="xy_model", format_func=t)
        model = sc.MODELS[model_key]
        st.caption(t("Equazione: {v0}", v0=tx(model.equation)))
        xlogt = False
        if model.log_x:
            xlogt = st.radio(t("I valori di X sono"), ["Concentrazioni (le trasformo io in log₁₀)",
                                                    "Già in scala log₁₀"], key="xy_xlog",
                             horizontal=True, format_func=t).startswith("Concentrazioni")
        x_raw = sc.to_numeric(df[xcol]).to_numpy(float)
        x_fit = x_raw.copy()
        if xlogt:
            bad = ~(x_raw > 0) & np.isfinite(x_raw)
            if bad.any():
                st.info(t("{v0} righe con X ≤ 0 (per esempio il controllo senza farmaco) sono escluse "
                 "dal fit, perché il logaritmo non è definito.", v0=int(bad.sum())))
            with np.errstate(divide="ignore", invalid="ignore"):
                x_fit = np.where(x_raw > 0, np.log10(x_raw), np.nan)
        for s in range(ny // reps):
            cc = ycols[s * reps:(s + 1) * reps]
            Y = np.column_stack([sc.to_numeric(df[c]).to_numpy(float) for c in cc])
            series.append({"name": _series_name(cc) if reps > 1 else str(cc[0]), "cols": cc, "Y": Y})
        tables = {}
        for s in series:
            X = np.repeat(x_fit, s["Y"].shape[1])
            Yf = s["Y"].ravel()
            st.markdown(f"#### {s['name']}")
            try:
                f = sc.fit_curve(X, Yf, model_key)
                fits[s["name"]] = f
                c1, c2 = st.columns([1.6, 1])
                c1.dataframe(tdf(f.table.round(5)), hide_index=True, width="stretch")
                c2.dataframe(tdf(f.gof.astype(str)), hide_index=True, width="stretch")
                for n in f.notes:
                    st.caption("⚠️ " + n)
                tables[f"Parametri {s['name']}"] = f.table
                tables[f"Bontà {s['name']}"] = f.gof.astype(str)
            except Exception as e:  # noqa: BLE001
                st.error(t("Il fit non converge per {v0}: {e}", v0=s['name'], e=e))
        cmp_ = None
        if len(fits) >= 2:
            st.markdown(t("#### Le curve sono diverse?"))
            try:
                ds = [(np.repeat(x_fit, s["Y"].shape[1]), s["Y"].ravel()) for s in series if s["name"] in fits]
                cmp_ = sc.compare_fits(ds, model_key)
                txt = t("Test F della somma extra dei quadrati: F ({dfn}, {dfd}) = {f}, {p}. ", dfn=cmp_['DFn'],
                        dfd=cmp_['DFd'], f=sc.fmt(cmp_['F']), p=sc.p_phrase(cmp_['P']))
                if cmp_["P"] < sc.ALPHA:
                    st.success(txt + t("Una sola curva non descrive bene tutti i dataset: le curve differiscono."))
                else:
                    st.info(txt + t("Il test non rileva differenze tra le curve, ma questo non dimostra che siano "
                                  "uguali: confronta gli intervalli di confidenza dei parametri."))
                tables["Confronto curve"] = pd.DataFrame([cmp_])
            except Exception as e:  # noqa: BLE001
                st.error(t("Confronto non eseguibile: {e}", e=e))
        if fits:
            show_interpretation(_interp(ip.curve_fit, fits, cmp_))
            with st.expander(t("🔎 Interpola valori incogniti (curva standard)")):
                txt = st.text_area(t("Valori di Y misurati, uno per riga"), key="xy_unk", height=110)
                lines_ = pd.Series([ln for ln in txt.splitlines() if ln.strip()], dtype="string")
                yy_all, bad_ = sc.parse_numbers(lines_)
                bad_ = [p for p in bad_ if p.kind != "ambiguous"]
                if bad_:
                    st.warning(t("Righe escluse perché non contengono un numero: {cells}.", cells=_cells(bad_)))
                yy = yy_all.dropna().to_numpy(float)
                if len(yy):
                    out = pd.DataFrame({"Y": yy})
                    xr = x_fit[np.isfinite(x_fit)]
                    for name, f in fits.items():
                        xv = f.interpolate(yy)
                        out[f"X ({name})"] = 10 ** xv if xlogt else xv
                        lo, hi = sorted(float(v) for v in f.predict(np.array([xr.min(), xr.max()])))
                        inside = (yy >= lo) & (yy <= hi)
                        col = t("Entro gli standard?") if len(fits) == 1 else t("Entro gli standard ({v0})?", v0=name)
                        out[col] = np.where(inside, t("sì"), t("no: estrapolato"))
                    st.dataframe(tdf(out), hide_index=True, width="stretch")
                    st.caption(t("I valori di Y fuori dal range della curva danno n.d. o stime poco affidabili."))
                    if (out.filter(like="?") == t("no: estrapolato")).any().any():
                        st.warning(t("Alcuni valori cadono fuori dal range degli standard: il risultato è un'estrapolazione "
                                     "e può essere molto impreciso. Conviene diluire il campione (o concentrarlo) e "
                                     "ripetere la misura."))
                    tables["Interpolazione"] = out
            st.download_button(t("⬇️ Scarica i risultati in Excel"), sc.to_excel({tx(k): tdf(v) for k, v in tables.items()}), file_name="StatLab_XY.xlsx",
                               key="xy_dlx")
    with t_gr:
        if not series:
            return
        left, right = st.columns([1, 1.6])
        with left:
            show_reps = st.radio(t("Punti"), ["Media ± errore", "Tutte le repliche"], key="xy_pts",
                                 horizontal=True, format_func=t) == "Tutte le repliche"
            error = st.selectbox(t("Barre di errore"), ERRORS, key="xy_err", disabled=show_reps, format_func=t)
            xlabel = st.text_input(t("Titolo asse X"), str(xcol), key="xy_xlab")
            ylabel = st.text_input(t("Titolo asse Y"), t("Risposta"), key="xy_ylab")
            title = st.text_input(t("Titolo del grafico"), "", key="xy_title")
            colors = color_controls([s["name"] for s in series], "xy")
            size, fs = common_fig_controls("xy", 11, 8)
            xlog_axis = st.checkbox(t("Asse X logaritmico"), value=xlogt, key="xy_xlogax")
            curve = st.checkbox(t("Mostra la curva adattata"), True, key="xy_curve")
        with right:
            sp = []
            for s, col in zip(series, colors):
                xs = x_raw
                ok = np.isfinite(xs) & ((xs > 0) if xlog_axis else True)
                item = {"name": s["name"], "x": xs[ok], "Y": s["Y"][ok], "color": col}
                f = fits.get(s["name"])
                if curve and f is not None:
                    xv = x_fit[np.isfinite(x_fit)]
                    g = np.linspace(xv.min(), xv.max(), 300)
                    item["curve_x"] = 10 ** g if xlogt else g
                    item["curve_y"] = f.predict(g)
                sp.append(item)
            fig = pl.xy_plot(sp, xlog_axis, error, show_reps, xlabel, ylabel, title, size, fs)
            st.pyplot(fig, width="content")
            figure_downloads(fig, "XY")


# =============================================================== sezione: due vie


TW_DESIGNS = ["Tutte le misure indipendenti",
              "Misure ripetute su un fattore (es. gli stessi animali nel tempo)",
              "Misure ripetute su entrambi i fattori (es. ogni esperimento ha tutte le condizioni)"]


def _flip(comps):
    return [((c1[1], c1[0]), (c2[1], c2[0]), p) for c1, c2, p in comps]


TW_FORMATS = ["Stile Prism: una riga per livello del primo fattore, colonne = gruppi con le repliche",
              "Formato lungo: una riga per ogni misura, con le colonne dei fattori"]



# =============================================================== piano di analisi

_HIDE = {"on": False}          # True: il piano non è ancora accettato e i risultati restano nascosti
_PLAN = {"hist": None}         # versioni accettate del piano della sezione in corso (per l'Excel dei risultati)
PLAN_SECTIONS = {"tw": "🧩 Raggruppate", "col": "🔢 Colonne"}
NAV_TO_PLAN = {v: k for k, v in PLAN_SECTIONS.items()}


def _plan_fields(sec):
    """Le impostazioni che fanno parte del piano, con l'etichetta mostrata nell'interfaccia. Solo quelle che
    contano per il calcolo: titoli, colori e altre scelte del grafico non fanno parte del piano."""
    s = st.session_state
    if sec == "col":
        nmode = s.get("col_nmode", "Nessuna")
        design = s.get("col_design", "Gruppi indipendenti")
        param = str(s.get("col_gauss", "Gauss")).startswith("Gauss")
        paired = design.startswith("Dati appaiati")
        vs_value = design.startswith("Confronto con")
        welch = param and not paired and not vs_value and str(s.get("col_var", "")).startswith("Diverse")
        f = [("col_nmode", "Trasforma i dati")]
        if nmode not in ("Nessuna", "log10 dei valori"):
            f += [("col_nctrl", "Gruppo di controllo"), ("col_nref", "Riferimento")]
        f += [("col_sel", "Gruppi da analizzare"), ("col_design", "Disegno sperimentale"),
              ("col_gauss", "Distribuzione dei dati")]
        if vs_value:
            f.append((f"col_mu_{nmode}", "Valore teorico"))
        if param and not paired and not vs_value:
            f.append(("col_var", "Varianze"))
        if param and paired:
            f.append(("col_gg", "Correzione di Geisser-Greenhouse (consigliata)"))
        if not vs_value and len(s.get("col_sel") or []) >= 3:
            ph = f"col_ph_{paired}_{param}_{welch}"
            f.append((ph, "Confronti multipli (post hoc)"))
            if "controllo" in str(s.get(ph, "")):
                f.append(("col_ctrl", "Gruppo di controllo"))
        return f
    wide = str(s.get("tw_fmt", "")).startswith("Stile Prism")
    design = str(s.get("tw_design", "Tutte"))
    rm = not design.startswith("Tutte")
    mixed = design.startswith("Misure ripetute su un fattore")
    f = [("tw_fmt", "Formato della tabella")]
    if wide:
        f += [("tww_reps", "Repliche per gruppo"), ("tww_bname", "Nome del secondo fattore (le colonne)"),
              ("tww_yname", "Nome della variabile misurata"), ("tw_design", "Disegno sperimentale")]
        if mixed:
            f.append(("tww_rep", "Quale fattore è misurato ripetutamente sugli stessi soggetti?"))
    else:
        f += [("tw_design", "Disegno sperimentale"), ("tw_a", "Fattore A (asse X)"), ("tw_b", "Fattore B (colori)"),
              ("tw_y", "Valore misurato")]
        if rm:
            f.append(("tw_s", "Soggetto / esperimento"))
        if mixed:
            f.append(("tw_rep", "Quale fattore è misurato ripetutamente sugli stessi soggetti?"))
    f.append(("tw_nmode", "Trasforma i dati"))
    if s.get("tw_nmode", "Nessuna") != "Nessuna":
        nfac = "B" if str(s.get("tw_nfac", "(B)")).endswith("(B)") else "A"
        f += [("tw_nfac", "Livello di riferimento del fattore"), (f"tw_nref_{nfac}", "Livello di riferimento"),
              ("tw_nbys", "Per ciascun soggetto/esperimento")]
    f.append(("tw_cmp", "Confronti multipli"))
    f += [("tw_meth_rm", "Correzione"), ("tw_gg", "Correzione di Geisser-Greenhouse (consigliata)")] if rm else \
        [("tw_meth", "Correzione"), ("tw_int", "Includi l'interazione A × B")]
    f.append(("tw_plan", "Confronti pianificati"))
    if s.get("tw_plan"):
        f.append(("tw_plan_corr", "Correzione dei confronti pianificati"))
    f += [("tw_ed_b2", "Differenza tra due effetti: effetto di"), ("tw_ed_b1", "Differenza tra due effetti: rispetto a"),
          ("tw_ed_a2", "Differenza tra due effetti: in"), ("tw_ed_a1", "Differenza tra due effetti: rispetto a (livello)")]
    return f


def _plan_now(sec, data):
    s = st.session_state
    fields = [(k, lab, s[k]) for k, lab in _plan_fields(sec) if k in s]
    wiz = planmod.load_history(s.get(f"{sec}_plan_wiz"))
    return planmod.make(PLAN_SECTIONS[sec], fields, data, s.get(f"{sec}_plan_desc", ""), wiz)


def _plan_accept(sec, data):
    hist = planmod.load_history(st.session_state.get(f"{sec}_plan_ok"))
    hist.append(planmod.accept(_plan_now(sec, data)))
    st.session_state[f"{sec}_plan_ok"] = planmod.dump_history(hist)


def plan_panel(sec, data):
    """Pannello del piano di analisi, in cima alla scheda Analisi. Finché il piano non è accettato, i risultati
    (tabelle, P, grafici) restano nascosti; dopo, ogni cambiamento di dati o impostazioni viene segnalato."""
    _HIDE["on"], _PLAN["hist"] = False, None
    s = st.session_state
    hist = planmod.load_history(s.get(f"{sec}_plan_ok"))
    s.setdefault(f"{sec}_plan_on", False)
    on = bool(hist) or bool(s.get(f"{sec}_plan_on"))
    with st.expander(t("📋 Piano di analisi"), expanded=on):
        if not hist:
            st.toggle(t("Registra il piano prima di vedere i risultati"), key=f"{sec}_plan_on",
                      help=t("StatLab nasconde i risultati finché non hai scelto disegno, test e confronti e non hai "
                             "accettato il piano. Il piano si scarica in Excel con i dati e un'impronta che li "
                             "identifica: è la prova che l'analisi era decisa prima di vedere i P."))
            if not s.get(f"{sec}_plan_on"):
                st.caption(t("Facoltativo. Utile quando l'analisi deve essere decisa prima di vedere i risultati, per "
                             "esempio con confronti pianificati."))
                return
        st.text_area(t("Descrizione dell'esperimento e obiettivo"), key=f"{sec}_plan_desc", height=90,
                     placeholder=t("Che cosa hai misurato, su quali campioni, quante volte hai ripetuto "
                                   "l'esperimento e che cosa vuoi sapere."))
        cur = _plan_now(sec, data)
        if not hist:
            rows = planmod.summary_rows(cur, tx)[5:]        # stato, sezione, versione e descrizione sono sopra
            st.dataframe(pd.DataFrame(rows, columns=[t("Voce"), t("Valore")]), hide_index=True, width="stretch",
                         height=35 * (len(rows) + 1) + 3)
        st.download_button(t("📥 Scarica il piano (Excel)"), planmod.to_excel(cur if not hist else
                                                                              {**cur, "accepted": None}, data, hist, tx),
                           file_name=t("piano_di_analisi.xlsx"), key=f"{sec}_plan_dl",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        if not hist:
            st.info(t("Scegli qui sotto disegno, test e confronti, controlla il piano (anche nel file Excel) e poi "
                      "accettalo: solo allora StatLab calcola e mostra i risultati."))
            st.button(t("✅ Accetto il piano e calcolo i risultati"), key=f"{sec}_plan_b1", type="primary",
                      on_click=_plan_accept, args=(sec, data))
            _HIDE["on"] = True
            return
        last = hist[-1]
        _PLAN["hist"] = hist
        diffs = planmod.differences(last, cur, tx)
        st.success(t("Piano accettato il {d} (versione {n}).", d=last["accepted"].replace("T", " "), n=len(hist)))
        if diffs:
            st.warning(t("Dopo l'accettazione è cambiato qualcosa: i risultati qui sotto non corrispondono più al "
                         "piano accettato.") + "\n" + "\n".join(f"- {d}" for d in diffs))
            st.button(t("Registra le modifiche come nuova versione del piano"), key=f"{sec}_plan_b2",
                      on_click=_plan_accept, args=(sec, data))
            st.caption(t("Le versioni precedenti non si cancellano: restano nel foglio «Versioni» del file Excel."))


def _hidden_note():
    st.info(t("🔒 Risultati nascosti finché il piano di analisi non è accettato (pannello «📋 Piano di analisi» "
              "in cima a questa scheda)."))


def _discordance_warnings(rows, idata, log_base):
    """Avvisa quando la stessa coppia di condizioni è significativa in un livello dell'altro fattore e non in un
    altro, e dà subito il test diretto della differenza tra i due effetti."""
    if _HIDE["on"]:
        return
    for axis, (x1, x2), items in sc.discordant_pairs(rows):
        sig = [lev for lev, p in items if p < sc.ALPHA]
        ns = [lev for lev, p in items if p >= sc.ALPHA]
        data = idata if axis == "A" else idata.rename(columns={"A": "B", "B": "A"})
        try:
            r = sc.effect_difference(data, x1, x2, ns[0], sig[0], log_base)
            est = (t("rapporto tra gli effetti {v}×", v=sc.fmt(r["Rapporto tra gli effetti"])) if log_base
                   else t("differenza tra gli effetti {v}", v=sc.fmt(r["Differenza tra gli effetti"])))
            test = t("il test diretto dà {est}, {p}", est=est, p=sc.p_phrase(r["P"]))
        except Exception:  # noqa: BLE001
            test = t("usa il test della differenza tra due effetti qui sotto")
        st.warning(t("{x2} contro {x1} è significativo in {sig} ma non in {ns}. Questo da solo non dimostra che "
                     "l'effetto sia diverso tra {ns} e {sig}: {test}.", x1=x1, x2=x2, sig=", ".join(sig),
                     ns=", ".join(ns), test=test))


def _planned_block(idata, ca, cb, nmode):
    """Confronti scelti prima di vedere i dati e differenza tra due effetti (sezione Raggruppate)."""
    log_base = {"log10 dei valori": 10, "log2 fold change rispetto al controllo": 2}.get(nmode)
    a_lev = list(dict.fromkeys(idata.A))
    b_lev = list(dict.fromkeys(idata.B))
    with st.expander(t("🎯 Confronti pianificati e differenza tra due effetti"),
                     expanded=bool(st.session_state.get("tw_plan"))):
        st.caption(t("Se prima dell'esperimento avevi deciso pochi confronti precisi, scegli solo quelli: ognuno ha il "
                     "suo test e la correzione riguarda solo i confronti scelti, quindi la potenza è maggiore che "
                     "confrontando tutto con tutto. Vanno scelti prima di guardare i risultati, e il metodo va "
                     "dichiarato così nel lavoro."))
        options = {}
        for a in a_lev:
            for i, b1 in enumerate(b_lev):
                for b2 in b_lev[i + 1:]:
                    options[f"{a}: {b2} vs {b1}"] = ((a, b1), (a, b2))
        for b in b_lev:
            for i, a1 in enumerate(a_lev):
                for a2 in a_lev[i + 1:]:
                    options[f"{b}: {a2} vs {a1}"] = ((a1, b), (a2, b))
        if "tw_plan" in st.session_state:          # confronti rimasti da un'altra tabella
            st.session_state["tw_plan"] = [c for c in st.session_state["tw_plan"] if c in options]
        for k, lev in (("tw_ed_b2", b_lev), ("tw_ed_b1", b_lev), ("tw_ed_a2", a_lev), ("tw_ed_a1", a_lev)):
            if k in st.session_state and st.session_state[k] not in lev:
                del st.session_state[k]
        p1, p2 = st.columns([3, 1])
        chosen = p1.multiselect(t("Confronti scelti"), list(options), key="tw_plan",
                                help=t("Ogni voce confronta la seconda condizione con la prima: «Controllo: A vs Vuoto» "
                                       "è A meno Vuoto dentro Controllo."))
        corr = p2.radio(t("Correzione"), sc.PLANNED_CORR, key="tw_plan_corr", format_func=t)
        tab, r_ed = None, None
        hidden = _HIDE["on"]
        if chosen and hidden:
            _hidden_note()
        elif chosen:
            try:
                tab = sc.planned_comparisons(idata, [options[c] for c in chosen], corr, log_base)
                st.dataframe(tdf(tab.round(4)), hide_index=True)
                _discordance_warnings([(*options[c], p) for c, p in zip(chosen, tab["P corretto"])], idata, log_base)
                if log_base:
                    st.caption(t("Sui dati in logaritmo la differenza corrisponde a un rapporto: per esempio 1,5 "
                                 "vuol dire che la seconda condizione è 1,5 volte la prima."))
                st.caption(t("«Stessa direzione» conta i soggetti o esperimenti in cui la differenza va nello stesso "
                             "verso della media. «P di controllo (ranghi)» è il test di Wilcoxon (dati appaiati) o "
                             "di Mann-Whitney (gruppi indipendenti), da usare come verifica, non corretto."))
            except Exception as e:  # noqa: BLE001
                st.error(t("Analisi non eseguibile: {e}", e=e))
        st.markdown(t("**L'effetto di una condizione cambia tra due livelli dell'altro fattore?**"))
        st.caption(t("Per esempio: l'aumento dato dal gene B (A+B contro A) è diverso con e senza farmaco? "
                     "Un confronto significativo e uno no non bastano a dirlo: serve questo test."))
        e1, e2, e3, e4 = st.columns(4)
        b2 = e1.selectbox(t("Effetto di"), b_lev, index=min(1, len(b_lev) - 1), key="tw_ed_b2")
        b1 = e2.selectbox(t("rispetto a"), b_lev, index=0, key="tw_ed_b1")
        a2 = e3.selectbox(t("in"), a_lev, index=min(1, len(a_lev) - 1), key="tw_ed_a2")
        a1 = e4.selectbox(t("rispetto a"), a_lev, index=0, key="tw_ed_a1")
        if b1 == b2 or a1 == a2:
            st.info(t("Scegli due condizioni diverse e due livelli diversi."))
        elif hidden:
            _hidden_note()
        else:
            try:
                r = sc.effect_difference(idata, b1, b2, a1, a2, log_base)
                r_ed = r
                st.dataframe(tdf(pd.DataFrame([r]).round(4)), hide_index=True)
                st.markdown(sc.p_phrase(r["P"]) + " " + sc.stars(r["P"]))
                st.caption(t("Il test confronta l'effetto di {b2} rispetto a {b1} in {a2} con lo stesso effetto in "
                             "{a1}. Un P alto non dimostra che gli effetti siano uguali: dice che con questi dati non "
                             "si vede una differenza.", b1=b1, b2=b2, a1=a1, a2=a2))
            except Exception as e:  # noqa: BLE001
                st.error(t("Analisi non eseguibile: {e}", e=e))
        if "S" in idata.columns and b1 != b2 and not hidden:
            st.markdown(t("**Rapporto {b2} / {b1} in ogni esperimento**", b1=b1, b2=b2))
            st.caption(t("Ogni simbolo è un soggetto o esperimento, con lo stesso simbolo in tutti i livelli; la barra "
                         "colorata è la media geometrica con l'intervallo di confidenza al 95%. Sopra 1 la seconda "
                         "condizione è maggiore. Mostra quanto l'effetto è coerente tra esperimenti."))
            try:
                ratios = sc.ratios_by_subject(idata, b1, b2, log_base)
                r1, r2 = st.columns([1, 1.4])
                ylab = r1.text_input(t("Titolo asse Y"), f"{b2} / {b1}", key="tw_rp_ylab")
                rtitle = r1.text_input(t("Titolo del grafico"), "", key="tw_rp_title")
                size, fs = (9, 9), 12
                with r2:
                    fig = pl.ratio_plot(ratios, ylab, rtitle, size_cm=size, fs=fs)
                    st.pyplot(fig, width="content")
                    figure_downloads(fig, "rapporti")
            except Exception as e:  # noqa: BLE001
                st.error(t("Grafico non disponibile: {e}", e=e))
        if tab is not None and not tab.empty:
            _forest_block(tab, r_ed, (b1, b2, a1, a2), log_base, corr)


def _forest_block(tab, r_ed, ed_levels, log_base, corr):
    """Grafico a foresta dei confronti pianificati (e, a scelta, della differenza tra due effetti)."""
    st.markdown(t("**Grafico a foresta**"))
    st.caption(t("Un effetto per riga con il suo intervallo di confidenza; la linea tratteggiata indica nessun "
                 "effetto. In arancione gli effetti significativi dopo la correzione. Mostra insieme quanto è "
                 "grande ogni effetto e quanto è certo."))
    f1, f2 = st.columns([1, 1.6])
    ci = f1.radio(t("Intervalli di confidenza"), ["Corretti come i P", "Al 95% per ciascun confronto"],
                  key="tw_fp_ci", format_func=t,
                  help=t("Gli intervalli corretti usano la stessa correzione dei P (con Holm, la soglia che Holm "
                         "applica a ciascun confronto): un intervallo che non tocca la linea di nessun effetto "
                         "corrisponde a un confronto significativo dopo la correzione. Quelli al 95% sono più stretti "
                         "ma vanno letti senza correzione."))
    with_ed = r_ed is not None and f1.checkbox(t("Aggiungi la differenza tra i due effetti"), value=True,
                                               key="tw_fp_ed")
    xlab = f1.text_input(t("Titolo asse X"), t("Rapporto (IC)") if log_base else t("Differenza (IC)"),
                         key="tw_fp_xlab")
    ftitle = f1.text_input(t("Titolo del grafico"), "", key="tw_fp_title")
    corrected = ci == "Corretti come i P" and corr != "Nessuna"
    pre = "Rapporto " if log_base else ""
    lo_c, hi_c = (f"{pre}IC corretto (basso)", f"{pre}IC corretto (alto)") if corrected else \
        (f"{pre}IC 95% (basso)", f"{pre}IC 95% (alto)")
    est_c = "Rapporto" if log_base else "Differenza"
    rows = [{"label": tx(str(row.Confronto)), "est": float(row[est_c]), "lo": float(row[lo_c]),
             "hi": float(row[hi_c]), "p": float(row["P corretto"])} for _, row in tab.iterrows()]
    if with_ed:
        b1, b2, a1, a2 = ed_levels
        k = "Rapporto tra gli effetti" if log_base else "Differenza tra gli effetti"
        kl, kh = ("Rapporto IC 95% (basso)", "Rapporto IC 95% (alto)") if log_base else \
            ("IC 95% (basso)", "IC 95% (alto)")
        rows.append({"label": t("Effetto di {b2} vs {b1}: {a2} vs {a1}", b1=b1, b2=b2, a1=a1, a2=a2),
                     "est": float(r_ed[k]), "lo": float(r_ed[kl]), "hi": float(r_ed[kh]), "p": float(r_ed["P"]),
                     "sep": True})
    with f2:
        try:
            fig = pl.forest_plot(rows, log=bool(log_base), xlabel=xlab, title=ftitle,
                                 size_cm=(16, 2.2 + 1.3 * len(rows)))
            st.pyplot(fig, width="content")
            figure_downloads(fig, "foresta")
        except Exception as e:  # noqa: BLE001
            st.error(t("Grafico non disponibile: {e}", e=e))


def section_twoway():
    t_dati, t_an, t_gr = st.tabs([t("📋 Dati"), t("🧮 Analisi"), t("📈 Grafico")])
    with t_dati:
        fmt_tab = st.radio(t("Formato della tabella"), TW_FORMATS, key="tw_fmt", format_func=t)
        wide = fmt_tab.startswith("Stile Prism")
        if wide:
            dfw = data_block("tww", EX_TWW, False,
                             t("Prima colonna: i livelli del primo fattore, uno per riga (es. 0 h, 24 h, 48 h). Colonne "
                             "successive: i gruppi del secondo fattore, ciascuno con le sue repliche in colonne "
                             "adiacenti (es. WT 1, WT 2, WT 3, KO 1, …). Non serve nessuna colonna "
                             "che indichi il gruppo: basta il titolo delle colonne."))
            if _stop_if_empty(dfw, t_an, t_gr):
                return
            nval = max(1, dfw.shape[1] - 1)
            divs = [x for x in range(1, nval + 1) if nval % x == 0]
            guess = next((x for x in (4, 3, 2) if x in divs and nval > x), divs[-1])
            w1, w2, w3 = st.columns(3)
            reps = w1.selectbox(t("Repliche per gruppo"), divs, index=divs.index(guess), key="tww_reps")
            a_name = str(dfw.columns[0]) if dfw.shape[1] else "Fattore A"
            b_name = w2.text_input(t("Nome del secondo fattore (le colonne)"), t("Gruppo"), key="tww_bname").strip() or t("Gruppo")
            y_name = w3.text_input(t("Nome della variabile misurata"), t("Valore"), key="tww_yname").strip() or t("Valore")
            try:
                long_w, groups_w = sc.wide_grouped_to_long(dfw, reps, a_name, b_name, y_name)
                st.caption(t("Gruppi riconosciuti ({b_name}): {groups}, con {reps} repliche ciascuno; "
                             "livelli di {a_name}: {levels}.", b_name=b_name, groups=", ".join(groups_w),
                             reps=reps, a_name=a_name, levels=", ".join(dict.fromkeys(long_w[a_name]))))
            except Exception as e:  # noqa: BLE001
                st.error(t("Non riesco a interpretare la tabella: {e}", e=e))
                st.info(t("In stile Prism la prima colonna contiene i livelli del primo fattore, una riga ciascuno, e "
                          "le colonne successive i valori già calcolati, un valore per replica (per esempio WT 1, "
                          "WT 2, KO 1, KO 2). Se hai letture grezze, come segnale e normalizzatore per pozzetto, calcola "
                          "prima i rapporti e la media per esperimento. La pagina 🧭 Scegli l'analisi mostra un "
                          "esempio della tabella e offre un modello da scaricare."))
                return
        else:
            df = data_block("tw", EX_TW, False,
                            t("Formato lungo: una riga per ogni misura, con il livello del primo fattore, il livello "
                            "del secondo fattore e il valore (per esempio Tempo | Genotipo | Valore). "
                            "Per le misure ripetute aggiungi una colonna che identifica il soggetto o l'esperimento."))
            if _stop_if_empty(df, t_an, t_gr):
                return
    result, d = None, None
    with t_an:
        plan_panel("tw", dfw if wide else df)
        design = st.radio(t("Disegno sperimentale"), TW_DESIGNS, key="tw_design", format_func=t)
        rm = not design.startswith("Tutte")
        if wide:
            ca, cb, cy = a_name, b_name, y_name
            cs = "Soggetto" if rm else None
            rep_factor = None
            if design.startswith("Misure ripetute su un fattore"):
                rf = st.radio(t("Quale fattore è misurato ripetutamente sugli stessi soggetti?"),
                              [f"{ca} (le righe)", f"{cb} (le colonne)"], key="tww_rep", horizontal=True,
                              format_func=tx)
                rep_factor = "A" if rf.endswith("(le righe)") else "B"
            kind_d = "both" if design.startswith("Misure ripetute su entrambi") else ("mixed" if rm else None)
            df = sc.assign_subjects(long_w, ca, cb, kind_d, rep_factor) if rm else long_w.copy()
            df = df.drop(columns="_replica")
            if rm:
                st.caption({"both": t("Come in Prism, la replica 1 di ogni gruppo e di ogni riga è considerata lo "
                                      "stesso esperimento, la replica 2 un altro esperimento, e così via."),
                            "A": t("Come in Prism, ogni sottocolonna è un soggetto seguito lungo le righe."),
                            "B": t("Come in Prism, in ogni riga la replica 1 dei diversi gruppi è lo stesso soggetto.")}
                           [kind_d if kind_d == "both" else rep_factor])
            cols = list(df.columns)
        else:
            cols = list(df.columns)
            if len(cols) < 3:
                st.warning(t("Servono almeno tre colonne: fattore A, fattore B e valore."))
                return
            off = 1 if len(cols) >= 4 else 0
            c0, c1, c2, c3 = st.columns(4)
            ca = c1.selectbox(t("Fattore A (asse X)"), cols, off, key="tw_a")
            cb = c2.selectbox(t("Fattore B (colori)"), cols, off + 1, key="tw_b")
            cy = c3.selectbox(t("Valore misurato"), cols, off + 2, key="tw_y")
            cs = None
            if rm:
                cs = c0.selectbox(t("Soggetto / esperimento"), cols, 0, key="tw_s",
                                  help=t("La colonna che dice quali misure appartengono allo stesso animale, paziente o esperimento."))
            used = [x for x in (cs, ca, cb, cy) if x is not None]
            if len(set(used)) < len(used):
                st.warning(t("Scegli colonne diverse per ciascun ruolo."))
                return
        if not wide:
            rep_factor = None
            if design.startswith("Misure ripetute su un fattore"):
                rep_factor = st.radio(t("Quale fattore è misurato ripetutamente sugli stessi soggetti?"),
                                      [f"{ca} (fattore A)", f"{cb} (fattore B)"], key="tw_rep", horizontal=True)
                rep_factor = "A" if rep_factor.endswith("(fattore A)") else "B"
        with st.expander(t("⚖️ Normalizzazione (percentuale o fold change rispetto a un livello di riferimento)"),
                         expanded=False):
            m1, m2, m3 = st.columns(3)
            nmode = m1.selectbox(t("Trasforma i dati"), sc.NORM_MODES, key="tw_nmode", format_func=t)
            nfac = m2.radio(t("Livello di riferimento del fattore"), [f"{cb} (B)", f"{ca} (A)"], key="tw_nfac")
            nfac = "B" if nfac.endswith("(B)") else "A"
        try:
            base_df = df
            d0 = sc.prepare_rm_long(df, cs, ca, cb, cy) if rm else sc.prepare_long(df, ca, cb, cy)
            if nmode != "Nessuna":
                levels = list((d0.B if nfac == "B" else d0.A).cat.categories)
                ref = m3.selectbox(t("Livello di riferimento"), levels, key=f"tw_nref_{nfac}")
                fac_col = "B" if nfac == "B" else "A"
                feasible = rm and bool(d0.groupby("S")[fac_col].apply(lambda s: ref in set(s.astype(str))).all())
                by_s = feasible and m3.checkbox(t("Per ciascun soggetto/esperimento"), True, key="tw_nbys")
                if rm and not feasible:
                    with m3:
                        st.caption(t("I soggetti non sono misurati nel livello di riferimento, quindi la normalizzazione "
                                   "usa la media del riferimento e non il valore di ciascun soggetto."))
                with m3:
                    st.caption(t("Il riferimento è calcolato entro ogni livello dell'altro fattore e di ogni soggetto.")
                               if by_s else t("Il riferimento è calcolato entro ogni livello dell'altro fattore."))
                dn = sc.normalize_long(d0, nmode, nfac, ref, by_s)
                base_df = pd.DataFrame({ca: dn.A.astype(str), cb: dn.B.astype(str), cy: dn.Y})
                if rm:
                    base_df.insert(0, cs, dn.S.astype(str))
                st.caption(t("Analisi eseguita sui dati trasformati ({v0}).", v0=t(nmode)))
            comp = st.selectbox(t("Confronti multipli"), [f"Livelli di {cb} entro ogni {ca}",
                                                       f"Livelli di {ca} entro ogni {cb}", "Nessuno"], key="tw_cmp",
                                format_func=tx)
            cmp_key = "B entro A" if comp.startswith(f"Livelli di {cb}") else ("A entro B" if comp != "Nessuno" else "Nessuno")
            k1, k2 = st.columns(2)
            if not rm:
                method = k1.selectbox(t("Correzione"), sc.TW_METHODS, key="tw_meth", format_func=t)
                inter = k2.checkbox(t("Includi l'interazione A × B"), True, key="tw_int")
                d = sc.prepare_long(base_df, ca, cb, cy)
                result = sc.anova_twoway(base_df, ca, cb, cy, inter, cmp_key, method)
                label = t("ANOVA a due vie (somme dei quadrati di tipo III, valide anche con gruppi sbilanciati)")
            else:
                method = k1.selectbox(t("Correzione"), ["Šidák", "Holm-Šidák", "Bonferroni"], key="tw_meth_rm", format_func=t)
                gg = k2.checkbox(t("Correzione di Geisser-Greenhouse (consigliata)"), True, key="tw_gg")
                if design.startswith("Misure ripetute su entrambi"):
                    result, dd = sc.anova_twoway_rm(base_df, cs, ca, cb, cy, "both", cmp_key, method, gg)
                elif rep_factor == "B":
                    result, dd = sc.anova_twoway_rm(base_df, cs, ca, cb, cy, "mixed", cmp_key, method, gg)
                else:  # A ripetuto: si scambiano i ruoli per il calcolo
                    swapped = {"B entro A": "A entro B", "A entro B": "B entro A"}.get(cmp_key, "Nessuno")
                    result, dd = sc.anova_twoway_rm(base_df, cs, cb, ca, cy, "mixed", swapped, method, gg)
                    result.comparisons = _flip(result.comparisons)
                d = sc.prepare_long(base_df, ca, cb, cy)
                label = tx(result.title)
            st.markdown(t("<div class='statlab-test'>Test eseguito: <b>{label}</b></div>", label=label), unsafe_allow_html=True)
            extra = {"Dati analizzati": base_df} if nmode != "Nessuna" else None
            show_checks(sc.grouped_checks(d))
            idata = pd.DataFrame({"A": base_df[ca].astype(str), "B": base_df[cb].astype(str),
                                  "Y": sc.to_numeric(base_df[cy]).to_numpy(float)})
            if rm:
                idata["S"] = base_df[cs].astype(str).to_numpy()
            show_result(result, "due_vie", extra, interp=_interp(ip.twoway, result, nmode, ca, cb, idata))
            if result.comparisons:
                _discordance_warnings([(c1, c2, p) for c1, c2, p in result.comparisons], idata,
                                      {"log10 dei valori": 10, "log2 fold change rispetto al controllo": 2}.get(nmode))
            _planned_block(idata, ca, cb, nmode)
        except Exception as e:  # noqa: BLE001
            st.error(t("Analisi non eseguibile: {e}", e=e))
            if d is None:
                try:
                    d = sc.prepare_long(df, ca, cb, cy)
                except Exception:  # noqa: BLE001
                    d = None
    with t_gr:
        if _HIDE["on"]:
            _hidden_note()
            return
        if d is None or d.empty:
            return
        left, right = st.columns([1, 1.6])
        with left:
            kind = st.selectbox(t("Tipo di grafico"), ["Barre + punti", "Barre", "Punti (media ± errore)",
                                                    "Linee (media ± errore)"], key="tw_kind",
                                help=t("Le linee sono adatte agli andamenti nel tempo."), format_func=t)
            swap = st.checkbox(t("Metti {cb} sull'asse X e {ca} nei colori", cb=cb, ca=ca), key="tw_swap")
            dp, xa, xb = d, ca, cb
            comps = result.comparisons if result is not None else []
            if swap:
                dp = d.rename(columns={"A": "B", "B": "A"})
                xa, xb = cb, ca
                comps = _flip(comps)
            error = st.selectbox(t("Barre di errore"), ERRORS, key="tw_err", format_func=t)
            ylabel = st.text_input(t("Titolo asse Y"), str(cy), key="tw_ylab")
            title = st.text_input(t("Titolo del grafico"), "", key="tw_title")
            colors = color_controls(list(dp.B.cat.categories), f"tw_{swap}")
            show, style, only = sig_controls("tw", bool(comps))
            size, fs = common_fig_controls("tw", 12, 8)
            ylog = st.checkbox(t("Asse Y logaritmico"), key="tw_ylog")
        with right:
            fig = pl.grouped_plot(dp, xa, xb, kind, error, colors, ylabel, title, comps, style, only, size,
                                  fs, ylog=ylog, show_sig=show)
            st.pyplot(fig, width="content")
            figure_downloads(fig, "due_vie")


# =============================================================== sezione: SuperPlot


def section_superplot():
    t_dati, t_an, t_gr = st.tabs([t("📋 Dati"), t("🧮 Analisi"), t("📈 Grafico")])
    with t_dati:
        df = data_block("sp", EX_SP, False,
                        t("Una riga per ogni misura singola (cellula, campo, pozzetto), con tre colonne: la condizione, "
                        "la replica biologica da cui proviene (esperimento indipendente, animale, paziente) e il valore. "
                        "È il formato in cui escono di solito i dati da ImageJ/Fiji o dal citofluorimetro."))
        if _stop_if_empty(df, t_an, t_gr):
            return
    cols = list(df.columns)
    res, d = None, None
    with t_an:
        if len(cols) < 3:
            st.warning(t("Servono tre colonne: condizione, replica biologica, valore."))
            return
        st.info(t("Le singole cellule non sono repliche indipendenti: le cellule dello stesso esperimento si somigliano "
                "tra loro. Qui il test usa una sola misura per esperimento (la media o la mediana delle sue cellule), "
                "così n è il numero di esperimenti indipendenti. È l'approccio dei SuperPlot (Lord et al., "
                "J Cell Biol 2020)."))
        c1, c2, c3 = st.columns(3)
        cc = c1.selectbox(t("Condizione"), cols, 0, key="sp_c")
        cr = c2.selectbox(t("Replica biologica"), cols, 1, key="sp_r")
        cy = c3.selectbox(t("Valore misurato"), cols, 2, key="sp_y")
        if len({cc, cr, cy}) < 3:
            st.warning(t("Scegli tre colonne diverse."))
            return
        try:
            d0 = sc.prepare_nested(df, cc, cr, cy)
            pairable = sc.can_pair(d0)
            k1, k2 = st.columns(2)
            summ = k1.radio(t("Riassunto di ogni replica"), ["Media", "Mediana"], key="sp_sum", horizontal=True,
                            help=t("La mediana è più robusta se in ogni esperimento ci sono cellule anomale."), format_func=t)
            paired = k2.checkbox(t("Ogni replica contiene tutte le condizioni (test appaiato)"), pairable,
                                 key=f"sp_pair_{pairable}", disabled=not pairable,
                                 help=t("Per esempio: in ogni esperimento hai trattato sia il controllo sia il campione. "
                                      "In questo caso il test appaiato è quello corretto, perché le misure dello stesso "
                                      "esperimento non sono indipendenti. È più potente quando gli esperimenti "
                                      "differiscono molto tra loro; con pochi esperimenti può esserlo meno. Scegli in "
                                      "base al disegno, non in base al P che ne risulta."))
            res, d = sc.nested_analysis(df, cc, cr, cy, summ, paired and pairable)
            st.markdown(t("<div class='statlab-test'>Test eseguito: <b>{v0}</b></div>", v0=tx(res.title)), unsafe_allow_html=True)
            groups = {c: res.summary[res.summary.C == c].Riepilogo.to_numpy(float) for c in d.C.cat.categories}
            show_checks(sc.design_checks(groups, paired=res.paired)[:-1] + [(
                "info", t("Le repliche tecniche (le cellule) sono già riassunte per ogni replica biologica: "
                          "qui n è corretto per costruzione."))])
            summ_tab = res.summary.rename(columns={"C": cc, "R": cr, "N": "Cellule"}).drop(columns="Riepilogo")
            show_result(res, "superplot", {"Riepilogo per replica": summ_tab}, interp=_interp(ip.superplot, res))
            with st.expander(t("⚠️ Che cosa succederebbe trattando ogni cellula come indipendente")):
                nv = res.naive
                st.error(t("Analizzando tutte le cellule con il test «{test}» (n = {ns}) si otterrebbe {p}. **Questo P "
                           "è sbagliato**: considera indipendenti misure che non lo sono (pseudoreplicazione) e "
                           "sopravvaluta molto la precisione.", test=tx(nv['test']),
                           ns=", ".join(f"{c}: {n}" for c, n in nv["n"].items()), p=sc.p_phrase(nv['p'])))
                vc = res.vc
                if np.isfinite(vc["icc"]):
                    st.caption(t("Con una correlazione intra-replica di {v0}, le {v1} cellule "
                     "valgono quanto circa {v2} misure indipendenti. In simulazioni senza "
                     "alcun effetto reale (3 esperimenti × 50 cellule), l'analisi per cellula dà un falso "
                     "positivo circa una volta su due, il test sulle repliche nel 5% dei casi.", v0=sc.fmt(vc['icc']), v1=vc['n_cells'], v2=sc.fmt(vc['n_eff'])))
        except Exception as e:  # noqa: BLE001
            st.error(t("Analisi non eseguibile: {e}", e=e))
            res = None
    with t_gr:
        if res is None:
            return
        left, right = st.columns([1, 1.6])
        with left:
            error = st.selectbox(t("Barre di errore (tra repliche)"), ERRORS, key="sp_err", format_func=t)
            ylabel = st.text_input(t("Titolo asse Y"), str(cy), key="sp_ylab")
            title = st.text_input(t("Titolo del grafico"), "", key="sp_title")
            colors = color_controls(list(d.R.cat.categories), "sp")
            show, style, only = sig_controls("sp", bool(res.comparisons))
            size, fs = common_fig_controls("sp", 12, 9)
            with st.expander(t("Altre opzioni")):
                psize = st.slider(t("Dimensione delle cellule"), 2, 40, 10, key="sp_ps")
                alpha = st.slider(t("Trasparenza delle cellule"), 0.1, 1.0, 0.55, 0.05, key="sp_alpha")
                xrot = st.slider(t("Rotazione etichette X"), 0, 90, 0, 15, key="sp_xrot")
        with right:
            fig = pl.superplot(d, res.summary, res.paired, error, colors, ylabel, title, res.comparisons, style, only,
                               size, fs, psize, show, xrot=xrot, cell_alpha=alpha)
            st.pyplot(fig, width="content")
            figure_downloads(fig, "superplot")
            st.caption(t("Punti piccoli: le singole cellule, colorate per replica. Simboli grandi: media (o mediana) di "
                       "ogni replica. Linea e barre: media e variabilità delle repliche, cioè dei dati usati nel test."))


# =============================================================== sezione: correlazione


def section_correlation():
    t_dati, t_an, t_gr = st.tabs([t("📋 Dati"), t("🧮 Analisi"), t("📈 Grafico")])
    with t_dati:
        df = data_block("co", EX_CORR, True,
                        t("Due colonne misurate sugli stessi campioni, una riga per campione "
                        "(per esempio livello di mRNA e livello di proteina)."))
        if _stop_if_empty(df, t_an, t_gr):
            return
    cols = list(df.columns)
    res = None
    with t_an:
        if len(cols) < 2:
            st.warning(t("Servono almeno due colonne."))
            return
        c1, c2 = st.columns(2)
        cx = c1.selectbox(t("Variabile X"), cols, 0, key="co_x")
        cy = c2.selectbox(t("Variabile Y"), cols, 1, key="co_y")
        x = sc.to_numeric(df[cx]).to_numpy(float)
        y = sc.to_numeric(df[cy]).to_numpy(float)
        try:
            res = sc.correlation(x, y)
            show_result(res, "correlazione", interp=_interp(ip.correlation, res))
            st.caption(t("Pearson misura la relazione lineare e presuppone dati circa gaussiani; Spearman usa i "
                       "ranghi ed è adatto a relazioni monotone non lineari o con valori anomali. Una correlazione "
                       "non dimostra un rapporto di causa ed effetto."))
        except Exception as e:  # noqa: BLE001
            st.error(t("Analisi non eseguibile: {e}", e=e))
    with t_gr:
        if res is None:
            return
        left, right = st.columns([1, 1.6])
        with left:
            xlabel = st.text_input(t("Titolo asse X"), str(cx), key="co_xl")
            ylabel = st.text_input(t("Titolo asse Y"), str(cy), key="co_yl")
            title = st.text_input(t("Titolo del grafico"), "", key="co_t")
            color = st.color_picker(t("Colore dei punti"), "#0072B2", key="co_col")
            line = st.checkbox(t("Retta di regressione con banda di confidenza al 95%"), True, key="co_line")
            txt = st.radio(t("Scritta sul grafico"), ["r di Pearson e P", "ρ di Spearman e P", "Nessuna"], key="co_txt", format_func=t)
            size, fs = common_fig_controls("co", 10, 9)
        with right:
            f = res.fit
            xs = np.linspace(f["x"].min(), f["x"].max(), 200)
            band = (xs, *sc.regression_band(f["x"], f["y"], xs))
            tab = res.table.set_index("Parametro").Valore
            text = None
            if txt.startswith("r di"):
                text = f"r = {tab['r di Pearson']}\n{sc.p_phrase(res.p)}"
            elif txt.startswith("ρ"):
                text = f"ρ = {tab['ρ di Spearman']}\nP {tab['P (Spearman, due code)'].split()[0]}"
            fig = pl.correlation_plot(f["x"], f["y"], band, color, xlabel, ylabel, title, text, size, fs, show_line=line)
            st.pyplot(fig, width="content")
            figure_downloads(fig, "correlazione")


# =============================================================== sezione: volcano


@st.cache_data(show_spinner=False, max_entries=8)
def _volcano_cached(df, name_col, g1, g2, is_log, test):
    return sc.volcano_from_replicates(df, name_col, list(g1), list(g2), is_log, paired=test == "t appaiato",
                                      welch=test == "t di Welch")


def section_volcano():
    t_dati, t_an, t_gr = st.tabs([t("📋 Dati"), t("🧮 Analisi"), t("📈 Grafico")])
    with t_dati:
        df = data_block("vo", EX_VOL, False,
                        t("Una riga per gene o proteina. Puoi incollare i valori delle repliche (StatLab calcola "
                        "fold change e P) oppure una tabella che contiene già log2 fold change e P "
                        "(per esempio l'output di DESeq2, limma o Perseus)."))
        if _stop_if_empty(df, t_an, t_gr):
            return
    cols = list(df.columns)
    v = None
    with t_an:
        if len(cols) < 3:
            st.warning(t("Servono almeno tre colonne."))
            return
        mode = st.radio(t("Cosa contiene la tabella?"), ["Valori delle repliche dei due gruppi",
                                                      "Fold change e P già calcolati"], key="vo_mode", horizontal=True, format_func=t)
        name_col = st.selectbox(t("Colonna con i nomi"), cols, 0, key="vo_name")
        others = [c for c in cols if c != name_col]
        try:
            if mode.startswith("Valori"):
                c1, c2 = st.columns(2)
                half = len(others) // 2
                g1 = c1.multiselect(t("Repliche del gruppo di riferimento (controllo)"), others, others[:half], key="vo_g1")
                g2 = c2.multiselect(t("Repliche del gruppo confrontato (trattato)"), others, others[half:], key="vo_g2")
                k1, k2 = st.columns(2)
                is_log = k1.checkbox(t("I valori sono già in scala log₂"), False, key="vo_islog")
                test = k2.selectbox(t("Test per ogni riga"), ["t di Welch", "t di Student", "t appaiato"], key="vo_test", format_func=t)
                if len(g1) < 2 or len(g2) < 2:
                    st.info(t("Servono almeno 2 repliche per gruppo."))
                    return
                if min(len(g1), len(g2)) < 3:
                    show_checks([("warning", "Con 2 repliche per gruppo il t test per riga stima la variabilità da due "
                                             "soli valori: la lista dei significativi sarà poco affidabile. Per dati "
                                             "omici servono almeno 3 repliche biologiche, meglio 4 o più.")])
                v = _volcano_cached(df, name_col, tuple(g1), tuple(g2), is_log, test)
                st.caption(t("log₂FC = media log₂(trattato) − media log₂(controllo). Valori ≤ 0 esclusi dalla "
                           "trasformazione logaritmica."))
            else:
                c1, c2, c3 = st.columns(3)
                cfc = c1.selectbox(t("Colonna del fold change"), others, 0, key="vo_fc")
                cp = c2.selectbox(t("Colonna del P"), others, min(1, len(others) - 1), key="vo_p")
                cpa = c3.selectbox(t("Colonna del P aggiustato"), ["(calcola con Benjamini-Hochberg)"] + others, key="vo_padj",
                                   format_func=tx)
                fc_log = st.checkbox(t("Il fold change è già in log₂"), True, key="vo_fclog")
                v = sc.volcano_from_table(df, name_col, cfc, cp, None if cpa.startswith("(") else cpa, fc_log)
            s1, s2, s3 = st.columns(3)
            fc_thr = s1.number_input(t("Soglia |log₂FC|"), 0.0, 20.0, 1.0, 0.1, key="vo_fct")
            p_thr = s2.number_input(t("Soglia P"), 0.0001, 0.5, 0.05, 0.01, format="%.4f", key="vo_pt")
            use_adj = s3.checkbox(t("Usa il P aggiustato (FDR, consigliato)"), True, key="vo_adj")
            v = sc.classify_volcano(v, fc_thr, p_thr, use_adj)
            cnt = v.Esito.value_counts()
            m1, m2, m3 = st.columns(3)
            m1.metric(t("Aumentati"), int(cnt.get("Aumentato", 0)))
            m2.metric(t("Diminuiti"), int(cnt.get("Diminuito", 0)))
            m3.metric(t("Analizzati"), int((v.Esito != "Non valutabile").sum()))
            sig = v[v.Esito.isin(["Aumentato", "Diminuito"])].sort_values("P aggiustato (BH)" if use_adj else "P")
            st.markdown(t("**Significativi**"))
            st.dataframe(tdf(sig), hide_index=True, width="stretch", height=280)
            st.download_button(t("⬇️ Scarica i risultati in Excel"),
                               sc.to_excel({tx("Significativi"): tdf(sig), tx("Tutti"): tdf(v)}), file_name="StatLab_volcano.xlsx",
                               key="vo_dlx")
            if not use_adj:
                st.warning(t("Con migliaia di test, il P non aggiustato produce molti falsi positivi: "
                           "per le liste di geni o proteine è preferibile il P aggiustato (FDR)."))
        except Exception as e:  # noqa: BLE001
            st.error(t("Analisi non eseguibile: {e}", e=e))
            v = None
    with t_gr:
        if v is None:
            return
        left, right = st.columns([1, 1.6])
        with left:
            ntop = st.slider(t("Etichetta i più significativi"), 0, 40, 10, key="vo_ntop",
                             help=t("Tutte le etichette richieste vengono mostrate; se sono molto affollate, aumenta le dimensioni del grafico."))
            extra = st.text_input(t("Etichetta anche questi nomi (separati da virgola)"), "", key="vo_lab")
            title = st.text_input(t("Titolo del grafico"), "", key="vo_t")
            cc = st.columns(3)
            colors = {"Aumentato": cc[0].color_picker(t("Aumentati"), "#D55E00", key="vo_cu"),
                      "Diminuito": cc[1].color_picker(t("Diminuiti"), "#0072B2", key="vo_cd"),
                      "Non significativo": cc[2].color_picker(t("Non signif."), "#BBBBBB", key="vo_cn")}
            psize = st.slider(t("Dimensione dei punti"), 2, 60, 14, key="vo_ps")
            size, fs = common_fig_controls("vo", 12, 10)
        with right:
            key = "P aggiustato (BH)" if use_adj else "P"
            top = v[v.Esito.isin(["Aumentato", "Diminuito"])].nsmallest(ntop, key).Nome.tolist()
            labels = set(top) | {s.strip() for s in extra.split(",") if s.strip()}
            fig = pl.volcano_plot(v, fc_thr, p_thr, use_adj, labels, colors, title=title, size_cm=size, fs=fs,
                                  point_size=psize)
            st.pyplot(fig, width="content")
            figure_downloads(fig, "volcano")


# =============================================================== sezione: sopravvivenza


def section_survival():
    t_dati, t_an, t_gr = st.tabs([t("📋 Dati"), t("🧮 Analisi"), t("📈 Grafico")])
    with t_dati:
        df = data_block("sv", EX_SV, False,
                        t("Una riga per soggetto: tempo di osservazione, evento (1 = evento avvenuto, "
                        "0 = censurato, cioè perso al follow-up o vivo alla fine) e gruppo."))
        if _stop_if_empty(df, t_an, t_gr):
            return
    cols = list(df.columns)
    curves, res = None, None
    with t_an:
        if len(cols) < 2:
            st.warning(t("Servono almeno le colonne tempo ed evento."))
            return
        c1, c2, c3 = st.columns(3)
        ct = c1.selectbox(t("Tempo"), cols, 0, key="sv_t")
        ce = c2.selectbox(t("Evento (1/0)"), cols, 1 if len(cols) > 1 else 0, key="sv_e")
        cg = c3.selectbox(t("Gruppo"), ["(nessuno)"] + cols, 3 if len(cols) > 2 else 0, key="sv_g", format_func=tx)
        try:
            res, curves = sc.survival_analysis(df, ct, ce, None if cg == "(nessuno)" else cg)
            show_result(res, "sopravvivenza", interp=_interp(ip.survival, res, curves))
        except Exception as e:  # noqa: BLE001
            st.error(t("Analisi non eseguibile: {e}", e=e))
    with t_gr:
        if not curves:
            return
        left, right = st.columns([1, 1.6])
        with left:
            xlabel = st.text_input(t("Titolo asse X"), str(ct), key="sv_xlab")
            percent = st.checkbox(t("Sopravvivenza in percentuale"), True, key="sv_pct")
            ylabel = st.text_input(t("Titolo asse Y"), t("Sopravvivenza (%)") if percent else t("Probabilità di sopravvivenza"),
                                   key=f"sv_ylab_{percent}")
            title = st.text_input(t("Titolo del grafico"), "", key="sv_title")
            colors = color_controls(list(curves), "sv")
            colors = ["#000000" if c.upper() == "#FFFFFF" else c for c in colors]
            show_c = st.checkbox(t("Segna i dati censurati"), True, key="sv_cens")
            show_p = st.checkbox(t("Scrivi il P del log-rank sul grafico"), res is not None and res.p is not None,
                                 key="sv_pshow")
            size, fs = common_fig_controls("sv", 11, 8)
        with right:
            ptxt = f"Log-rank {sc.p_phrase(res.p)}" if (show_p and res is not None and res.p is not None) else None
            fig = pl.km_plot(curves, colors, xlabel, ylabel, title, percent, show_c, size, fs, p_text=ptxt)
            st.pyplot(fig, width="content")
            figure_downloads(fig, "sopravvivenza")


# =============================================================== guida


def section_figure():
    panels = st.session_state.setdefault("_panels", [])
    st.markdown(t("Raccogli i grafici delle altre sezioni con **➕ Aggiungi alla figura** e componili qui in "
                "un'unica figura con pannelli A, B, C. Ogni pannello è una copia del grafico nel momento in cui "
                "l'hai aggiunto: se cambi i dati, aggiungilo di nuovo e togli la versione vecchia."))
    if not panels:
        st.info(t("La figura è vuota. Vai in una sezione (per esempio 🔢 Colonne), prepara il grafico e premi "
                "**➕ Aggiungi alla figura** sotto l'immagine."))
        return
    c1, c2, c3 = st.columns(3)
    preset = c1.selectbox(t("Larghezza della figura"), list(pl.FIG_WIDTHS), index=2, key="fig_preset",
                          help=t("Le misure standard delle riviste: 8,5 cm per una colonna, 17,4 cm per la pagina "
                               "intera. Conviene controllare le istruzioni per gli autori."), format_func=t)
    width = pl.FIG_WIDTHS[preset] or c1.number_input(t("Larghezza (cm)"), 5.0, 40.0, 17.4, 0.1, key="fig_w")
    ncols = c2.number_input(t("Colonne"), 1, 4, 2, key="fig_cols")
    row_h = c2.number_input(t("Altezza di ogni riga (cm)"), 3.0, 25.0, 7.0, 0.5, key="fig_rowh")
    fs = c3.number_input(t("Dimensione del testo (pt)"), 5, 16, 8, key="fig_fs",
                         help=t("Lo stesso corpo per tutti i pannelli; le riviste chiedono di solito 6 o 8 pt."))
    letters = c3.selectbox(t("Lettere dei pannelli"), list(pl.LETTER_STYLES), key="fig_letters", format_func=t)
    font_control("fig", c1)

    st.markdown(t("##### Pannelli"))
    lab = pl.LETTER_STYLES.get(letters, pl.LETTER_STYLES["A, B, C"])
    move = None
    for i, p in enumerate(panels):
        orig = _panel_title(p)
        with st.container(border=True):
            a, b, c, d = st.columns([0.6, 3, 1.4, 1.6], vertical_alignment="bottom")
            a.markdown(f"**{lab(i) or i + 1}**")
            k = f"_pan_{p['id']}"
            st.session_state.setdefault(f"{k}_t", orig if p["title"] is None else p["title"])
            p["title"] = b.text_input(t("Titolo ({v0})", v0=t(p['source'])), key=f"{k}_t",
                                      help=t("Lascialo vuoto per un pannello senza titolo."))
            st.session_state.setdefault(f"{k}_s", min(p["span"], int(ncols)))
            if st.session_state[f"{k}_s"] > int(ncols):
                st.session_state[f"{k}_s"] = int(ncols)
            p["span"] = c.selectbox(t("Colonne occupate"), list(range(1, int(ncols) + 1)), key=f"{k}_s")
            e1, e2, e3 = d.columns(3)
            if e1.button("⬆️", key=f"{k}_b1", disabled=i == 0, help=t("Sposta prima")):
                move = (i, i - 1)
            if e2.button("⬇️", key=f"{k}_b2", disabled=i == len(panels) - 1, help=t("Sposta dopo")):
                move = (i, i + 1)
            if e3.button("🗑️", key=f"{k}_b3", help=t("Togli dalla figura")):
                move = (i, None)
    if move:
        i, j = move
        p = panels.pop(i)
        if j is not None:
            panels.insert(j, p)
        st.rerun()

    fig = pl.compose(panels, width, int(ncols), row_h, fs, letters)
    st.image(pl.fig_bytes(fig, "png", 200), width="content")
    w_in, h_in = fig.get_size_inches()
    st.caption(t("Dimensioni: {v0:.1f} × {v1:.1f} cm. Le lettere seguono l'ordine dei pannelli; "
     "i pannelli occupano le righe da sinistra a destra.", v0=w_in * 2.54, v1=h_in * 2.54))
    figure_downloads(fig, "figura", add=False)
    plt.close(fig)
    st.caption(t("I pannelli restano disponibili finché StatLab è aperto, ma non vengono salvati nel file del "
               "progetto: riaprendo il progetto ritrovi dati e impostazioni e puoi ricomporre la figura."))
    if st.button(t("Svuota la figura"), key="fig_b1"):
        st.session_state["_panels"] = []
        st.rerun()


def _panel_title(p):
    import inspect
    fn = getattr(pl, p["fn"]).__wrapped__
    ba = inspect.signature(fn).bind(*p["args"], **p["kw"])
    return ba.arguments.get("title", "") or ""


GUIDE_DIR = Path(__file__).resolve().parent / "guida"


def guide_chapters(lang: str) -> dict:
    """Capitoli della guida per lingua: {numero: (titolo, testo)}. I file si chiamano NN_nome.md e il
    numero NN è lo stesso in tutte le lingue; se una lingua non ha la guida si usa l'inglese, la lingua
    principale, e in mancanza di questo l'italiano."""
    folder = next((GUIDE_DIR / c for c in (lang, "en", "it") if any((GUIDE_DIR / c).glob("*.md"))),
                  GUIDE_DIR / lang)
    out = {}
    for f in sorted(folder.glob("*.md")):
        num = f.name.split("_", 1)[0]
        text = f.read_text(encoding="utf-8")
        first, _, body = text.partition("\n")
        out[num] = (first.lstrip("# ").strip(), body.strip())
    return out


def _goto_chapter(num):
    st.session_state["help_ch"] = num


def _wizard_reset():
    for k in [k for k in st.session_state if k.startswith("wz_")]:
        del st.session_state[k]


def _wizard_follow(updates):
    """Riprende il percorso della guida con alcune risposte cambiate (per esempio da tre a due fattori)."""
    for k in [k for k in st.session_state if k.startswith("wz_")]:
        if k not in ("wz_goal",):
            del st.session_state[k]
    for k, v in updates.items():
        st.session_state[f"wz_{k}"] = v


def _wizard_apply(adv, answers=None):
    for k, v in adv.settings.items():
        st.session_state[k] = v
    sec = NAV_TO_PLAN.get(adv.nav)
    if sec and answers is not None:
        # la guida apre un'analisi nuova: il piano riparte da qui (un piano accettato prima resta nei file
        # Excel e nei progetti già salvati)
        L = guided.L
        qa = []
        for q in guided.visible(answers):
            if q.key in answers:
                labels = dict(q.options)
                qa.append([L(*q.text), L(*labels[answers[q.key]]) if answers[q.key] in labels else str(answers[q.key])])
        qa.append([L("Analisi consigliata", "Suggested analysis"), adv.title])
        st.session_state[f"{sec}_plan_wiz"] = json.dumps(qa, ensure_ascii=False)
        st.session_state[f"{sec}_plan_ok"] = ""
        st.session_state[f"{sec}_plan_on"] = True
        desc = (st.session_state.get("wz_desc") or "").strip()
        if desc:
            st.session_state[f"{sec}_plan_desc"] = desc
    st.session_state["nav"] = adv.nav


def section_wizard():
    L = guided.L
    st.markdown(L("### Da dove parto?", "### Where do I start?"))
    st.caption(L("Rispondi a poche domande sul tuo esperimento: StatLab propone l'analisi, spiega perché e apre la "
                 "sezione giusta con le impostazioni già scelte. Puoi sempre cambiarle.",
                 "Answer a few questions about your experiment: StatLab suggests the analysis, explains why and "
                 "opens the right section with the settings already chosen. You can always change them."))
    answers, shown = {}, []
    if st.session_state.get("wz_per_level") and st.session_state.get("wz_factors") == "two":
        answers["per_level"] = True
    while True:
        nxt = [q for q in guided.visible(answers) if q.key not in answers and q not in shown]
        if not nxt:
            break
        q = nxt[0]
        shown.append(q)
        labels = dict(q.options)
        val = st.radio(L(*q.text), [v for v, _ in q.options], index=None, key=f"wz_{q.key}",
                       format_func=lambda v, lab=labels: L(*lab[v]))
        st.caption(L(*q.help))
        if val is None:
            break
        answers[q.key] = val
    # risposte rimaste da un percorso precedente e non più pertinenti: non contano
    if not guided.complete(answers):
        if answers:
            st.button(L("↺ Ricomincia", "↺ Start again"), key="wz_reset_b1", on_click=_wizard_reset)
        return
    adv = guided.advise(answers)
    st.divider()
    st.markdown(L("#### Analisi consigliata: ", "#### Suggested analysis: ") + adv.title)
    if adv.why:
        st.markdown(L("**Perché**", "**Why**") + "\n" + "\n".join(f"- {w}" for w in adv.why))
    if adv.alternatives:
        st.markdown(L("**Alternative**", "**Alternatives**") + "\n" +
                    "\n".join(f"- **{n}**: {w}" for n, w in adv.alternatives))
    for c in adv.cautions:
        st.warning(c)
    if adv.steps:
        st.markdown(L("**Poi**", "**Then**") + "\n" + "\n".join(f"- {w}" for w in adv.steps))
    lay = guided.layout(answers, adv)
    if lay is not None:
        st.markdown(L("**Come deve essere la tabella**", "**What the table must look like**"))
        st.markdown("\n".join(f"- {w}" for w in lay.notes))
        st.dataframe(lay.example, hide_index=True)
        buf = io.BytesIO()
        lay.template.to_excel(buf, index=False)
        st.download_button(L("📥 Scarica il modello vuoto (Excel)", "📥 Download the empty template (Excel)"),
                           buf.getvalue(), file_name=L("modello_StatLab.xlsx", "StatLab_template.xlsx"),
                           key="wz_tpl_dl", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.caption(L("Riempi il modello, poi nella sezione caricalo dalla scheda Dati o incollalo.",
                     "Fill in the template, then load it in the section's Data tab or paste it."))
    if adv.followup:
        label, updates = adv.followup
        st.button(label, key="wz_follow_b1", type="primary", on_click=_wizard_follow, args=(updates,))
    if adv.nav in NAV_TO_PLAN:
        st.text_area(L("Descrivi in poche righe l'esperimento e che cosa vuoi sapere (facoltativo)",
                       "Describe the experiment and what you want to find out in a few lines (optional)"),
                     key="wz_desc", height=90,
                     help=L("La descrizione e le risposte entrano nel piano di analisi: nella sezione StatLab "
                            "mostrerà i risultati solo dopo che avrai controllato e accettato il piano.",
                            "The description and the answers go into the analysis plan: in the section StatLab "
                            "will show the results only after you have checked and accepted the plan."))
    c1, c2 = st.columns(2)
    if adv.nav:
        c1.button(L("Apri «{s}» con queste impostazioni", "Open «{s}» with these settings").format(s=t(adv.nav)),
                  key="wz_apply_b1", type="primary", on_click=_wizard_apply, args=(adv, answers))
    c2.button(L("↺ Ricomincia", "↺ Start again"), key="wz_reset_b2", on_click=_wizard_reset)


def section_help():
    chapters = guide_chapters(i18n.lang())
    if not chapters:
        st.warning(t("La guida non è stata trovata nella cartella «guida»."))
        return
    nums = list(chapters)
    if st.session_state.get("help_ch") not in nums:
        st.session_state["help_ch"] = nums[0]
    left, right = st.columns([1, 3.2], gap="large")
    with left:
        st.radio(t("Capitoli"), nums, key="help_ch", format_func=lambda n: chapters[n][0])
    with right:
        num = st.session_state["help_ch"]
        title, body = chapters[num]
        st.markdown(f"## {title}")
        st.markdown(body)
        i = nums.index(num)
        st.divider()
        a, b = st.columns(2)
        if i > 0:
            a.button("◀ " + chapters[nums[i - 1]][0], key="help_b1", on_click=_goto_chapter, args=(nums[i - 1],),
                     width="stretch")
        if i < len(nums) - 1:
            b.button(chapters[nums[i + 1]][0] + " ▶", key="help_b2", on_click=_goto_chapter, args=(nums[i + 1],),
                     width="stretch")


# =============================================================== layout

def _load_project(raw: bytes, origin: str):
    tables, settings, meta = project.deserialize(raw)
    for k, df in tables.items():
        _set_base(k, df)
        st.session_state[f"{k}_current"] = st.session_state[f"{k}_base"]
    for k, v in settings.items():
        try:
            st.session_state[k] = v
        except Exception:  # noqa: BLE001
            pass
    st.session_state["proj_name"] = meta.get("name") or "progetto"
    saved = (meta.get("saved") or "").replace("T", " alle ")
    st.session_state["_load_msg"] = f"Aperto {origin}" + (f", salvato il {saved}" if saved else "") + "."


def _save_lang():
    i18n.save_pref(st.session_state["proj_lang"])


if "proj_lang" not in st.session_state:
    st.session_state["proj_lang"] = i18n.load_pref()
i18n.set_lang(st.session_state["proj_lang"])

with st.sidebar:
    st.selectbox("🌐 Lingua · Language", i18n.available(), format_func=i18n.LANGS.get, key="proj_lang",
                 on_change=_save_lang)
    st.markdown("## 📊 StatLab")
    st.caption(t("Statistica e grafici per il laboratorio"))
    st.markdown(t("#### 📁 Progetto"))
    if "_pending_load" in st.session_state:
        raw, origin = st.session_state.pop("_pending_load")
        try:
            _load_project(raw, origin)
        except Exception as e:  # noqa: BLE001
            st.session_state["_load_err"] = str(e)
        st.rerun()
    if "_load_msg" in st.session_state:
        st.success(st.session_state.pop("_load_msg"))
    if "_load_err" in st.session_state:
        st.error(st.session_state.pop("_load_err"))
    st.session_state.setdefault("proj_name", t("progetto"))
    st.session_state.setdefault("_session_id", pd.Timestamp.now().strftime("%Y%m%d-%H%M%S"))
    st.text_input(t("Nome del progetto"), key="proj_name")
    save_slot = st.container()
    up = st.file_uploader(t("Apri un progetto salvato (.statlab)"), type=["statlab"], key="proj_up")
    if up is not None and st.button(t("📂 Apri questo progetto"), key="proj_open", width="stretch"):
        st.session_state["_pending_load"] = (up.getvalue(), f"«{up.name}»")
        st.rerun()
    autos = project.list_autosaves(exclude_session=st.session_state["_session_id"])
    if autos:
        with st.expander(t("↩️ Sessioni recenti (salvate in automatico)")):
            for i, f in enumerate(autos):
                when = pd.Timestamp.fromtimestamp(f.stat().st_mtime).strftime("%d/%m/%Y alle %H:%M")
                if st.button(t("Riapri la sessione del {when}", when=when), key=f"proj_auto_{i}", width="stretch"):
                    st.session_state["_pending_load"] = (f.read_bytes(), f"la sessione del {when}")
                    st.rerun()
    st.divider()
    st.markdown(t("""
**Come si usa**
1. Non sai quale analisi fare? Parti da **🧭 Scegli l'analisi**. Altrimenti scegli la scheda in base al tipo di dati.
2. In **Dati** incolla o scrivi i valori (oppure premi «Carica l'esempio» per provare).
3. In **Analisi** scegli il disegno sperimentale: il test viene selezionato di conseguenza.
4. In **Grafico** personalizza e scarica la figura.
"""))
    st.caption(t("I dati restano sul tuo computer: nulla viene inviato in rete."))

st.title(t("StatLab"))
SECTIONS = {
    "🧭 Scegli l'analisi": section_wizard,
    "🔢 Colonne": section_columns,
    "📉 XY e curve": section_xy,
    "🧩 Raggruppate": section_twoway,
    "🧫 SuperPlot": section_superplot,
    "🔗 Correlazione": section_correlation,
    "🌋 Volcano plot": section_volcano,
    "⏳ Sopravvivenza": section_survival,
    "🖼️ Figura": section_figure,
    "❓ Guida": section_help,
}

# Mantiene le impostazioni delle sezioni non visibili: Streamlit cancella lo stato dei widget
# non disegnati, quindi a ogni esecuzione i valori vengono "fissati" nello stato di sessione.
for _k in list(st.session_state.keys()):
    if _k == "nav" or _k.startswith(("_", "proj_")) or "_editor_" in _k or _k.endswith(("_up", "_paste")) \
            or re.search(r"_(b\d|dl\w*|dlx|dln)$", _k):
        continue
    try:
        st.session_state[_k] = st.session_state[_k]
    except Exception:  # noqa: BLE001  (pulsanti e widget che non accettano un valore)
        pass

if "nav" not in st.session_state:
    st.session_state["nav"] = "🧭 Scegli l'analisi"
section = st.segmented_control(t("Sezione"), list(SECTIONS), key="nav", label_visibility="collapsed", format_func=t)
SECTIONS[section or "🧭 Scegli l'analisi"]()

# ---------------------------------------------------------------- salvataggio (dopo le sezioni:
# così il file contiene anche le modifiche appena fatte nelle tabelle)
_obj = project.build(st.session_state, st.session_state.get("proj_name") or "progetto")
_raw = project.dumps(_obj)
_name = re.sub(r"[^\w\- ]+", "_", st.session_state.get("proj_name") or "progetto").strip() or "progetto"
with save_slot:
    st.download_button(t("💾 Salva il progetto"), _raw, file_name=f"{_name}.statlab",
                       mime="application/json", key="proj_dl", width="stretch", type="primary",
                       help=t("Salva tabelle e impostazioni di tutte le schede in un unico file."))
_h = project.obj_hash(_obj)
if "_initial_hash" not in st.session_state:
    st.session_state["_initial_hash"] = _h
elif _h not in (st.session_state["_initial_hash"], st.session_state.get("_last_autosave")):
    project.write_autosave(st.session_state["_session_id"], _raw)
    st.session_state["_last_autosave"] = _h
