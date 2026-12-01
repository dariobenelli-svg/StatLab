"""StatLab, traduzioni.

I testi del programma sono scritti in italiano e fanno da chiave: t("Testo italiano") restituisce la
traduzione nella lingua scelta, oppure il testo italiano se la traduzione manca. I valori interni
(opzioni dei menu, nomi delle colonne usati nei calcoli, impostazioni salvate nei progetti) restano in
italiano, così un progetto si riapre uguale in qualunque lingua.
I cataloghi sono file JSON nella cartella «lingue», uno per lingua: {"testo italiano": "traduzione"}.
"""
from __future__ import annotations

import json
from pathlib import Path

LANGS = {"en": "English", "it": "Italiano", "es": "Español", "fr": "Français", "de": "Deutsch",
         "pt": "Português", "ru": "Русский", "zh": "中文"}
DEFAULT = "en"                 # lingua all'avvio, finché l'utente non ne sceglie un'altra
DIR = Path(__file__).resolve().parent / "lingue"
PREF = Path(__file__).resolve().parent / "preferenze.json"

_lang = "it"
_cat: dict[str, str] = {}
_cache: dict[str, dict] = {}
MISSING: set[str] = set()     # testi chiesti ma senza traduzione (usato dai test)


def catalog(code: str) -> dict:
    if code not in _cache:
        f = DIR / f"{code}.json"
        try:
            _cache[code] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        except (OSError, ValueError):
            _cache[code] = {}
    return _cache[code]


def set_lang(code: str):
    global _lang, _cat
    _lang = code if code in LANGS else "it"
    _cat = {} if _lang == "it" else catalog(_lang)


def available() -> list:
    """Lingue con un catalogo presente (l'italiano è sempre disponibile)."""
    return [c for c in LANGS if c == "it" or (DIR / f"{c}.json").exists()]


def lang() -> str:
    return _lang


def t(s: str, /, **kw) -> str:
    """Traduce un testo; i segnaposti {nome} vengono riempiti con i valori passati."""
    if not isinstance(s, str):
        return s
    out = s
    if _lang != "it":
        out = _cat.get(s)
        if out is None:
            MISSING.add(s)
            out = s
    if kw:
        try:
            return out.format(**kw)
        except (KeyError, IndexError, ValueError):
            return s.format(**kw)      # traduzione con segnaposti sbagliati: meglio l'originale
    return out


_patterns: list = []


def add_patterns(templates):
    """Modelli di etichette con parti variabili, per esempio «Media {n}»."""
    import re
    for tpl in templates:
        if any(t_ == tpl for _, t_ in _patterns):
            continue
        rx = "".join(f"(?P<{p[1:-1]}>.+?)" if p.startswith("{") else re.escape(p)
                     for p in re.split(r"(\{\w+\})", tpl) if p)
        _patterns.append((re.compile(rx + "$"), tpl))


def tx(s):
    """Traduzione di un valore mostrato (celle di tabella, nomi di colonna). I dati dell'utente non sono nel
    catalogo e restano come sono; le etichette con parti variabili si riconoscono dai modelli registrati."""
    if _lang == "it" or not isinstance(s, str):
        return s
    out = _cat.get(s)
    if out is not None:
        return out
    for rx, tpl in _patterns:
        mt = rx.match(s)
        if mt and tpl in _cat:
            try:
                return _cat[tpl].format(**{k: tx(v) for k, v in mt.groupdict().items()})
            except (KeyError, IndexError, ValueError):
                return s
    return s


def tdf(df):
    """Copia di una tabella con intestazioni e celle di testo tradotte, per la visualizzazione."""
    if _lang == "it" or df is None:
        return df
    out = df.copy()
    out.columns = [tx(c) for c in out.columns]
    if out.index.dtype == object:
        out.index = [tx(i) for i in out.index]
    import pandas as pd
    for i in range(out.shape[1]):
        col = out.iloc[:, i]
        # testo in tutte le forme di pandas: object, "string" e il tipo «str» predefinito da pandas 3
        if pd.api.types.is_object_dtype(col) or pd.api.types.is_string_dtype(col) or \
                isinstance(col.dtype, pd.CategoricalDtype):
            out.isetitem(i, col.astype(object).map(tx))
    return out


def load_pref() -> str:
    try:
        code = json.loads(PREF.read_text(encoding="utf-8")).get("lingua", DEFAULT)
    except (OSError, ValueError):
        code = DEFAULT
    return code if code in available() else "it"


def save_pref(code: str):
    try:
        PREF.write_text(json.dumps({"lingua": code}), encoding="utf-8")
    except OSError:
        pass
