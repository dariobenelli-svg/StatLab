"""
StatLab, salvataggio e apertura dei progetti.

Un progetto è un file di testo JSON (estensione .statlab) leggibile anche senza StatLab:
contiene le tabelle di tutte le schede, le impostazioni dell'interfaccia e i metadati
(data, versioni delle librerie). I risultati non vengono salvati: si ricalcolano dai dati,
così chi riapre il file ottiene esattamente gli stessi numeri.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import platform
import re
from pathlib import Path

import numpy as np
import pandas as pd

FORMAT = "statlab-project"
FORMAT_VERSION = 1


def _read_version() -> str:
    """Versione di StatLab, letta da CITATION.cff (l'unico posto in cui si aggiorna a ogni release)."""
    try:
        for line in (Path(__file__).resolve().parent / "CITATION.cff").read_text(encoding="utf-8").splitlines():
            if line.startswith("version:"):
                return line.split(":", 1)[1].strip().strip("'\"")
    except OSError:
        pass
    return "sconosciuta"


STATLAB_VERSION = _read_version()
DATA_KEYS = ["col", "xy", "tw", "tww", "sp", "co", "vo", "sv"]
AUTOSAVE_DIR = Path(__file__).resolve().parent / "autosalvataggi"
AUTOSAVE_KEEP = 5

_SKIP_RE = re.compile(r"(_editor_|_(b\d|dl\w*|dlx|dln)$|_(up|paste|names)$)")


def _is_setting(key: str) -> bool:
    if key.startswith(("_", "proj_")):
        return False
    if key.endswith(("_base", "_current", "_ver")):
        return False
    return not _SKIP_RE.search(key)


def _jsonable(v) -> bool:
    if isinstance(v, (str, bool, int, type(None))):
        return True
    if isinstance(v, float):
        return bool(np.isfinite(v))
    if isinstance(v, (list, tuple)):
        return all(isinstance(x, (str, int, float, bool)) for x in v)
    return False


def _cell(v):
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return None
    if hasattr(v, "item"):
        v = v.item()
    return v


def df_to_obj(df: pd.DataFrame) -> dict:
    return {
        "columns": [str(c) for c in df.columns],
        "types": ["num" if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])
                  else "text" for c in df.columns],
        "rows": [[_cell(v) for v in row] for row in df.itertuples(index=False, name=None)],
    }


def obj_to_df(obj: dict) -> pd.DataFrame:
    df = pd.DataFrame(obj["rows"], columns=obj["columns"])
    for c, t in zip(obj["columns"], obj["types"]):
        df[c] = pd.to_numeric(df[c], errors="coerce").astype(float) if t == "num" else df[c].astype("string")
    return df.reset_index(drop=True)


def _versions() -> dict:
    out = {"python": platform.python_version()}
    for mod in ("numpy", "pandas", "scipy", "statsmodels", "matplotlib", "streamlit"):
        try:
            out[mod] = __import__(mod).__version__
        except Exception:  # noqa: BLE001
            pass
    return out


def build(state, name: str = "progetto") -> dict:
    tables = {}
    for k in DATA_KEYS:
        df = state.get(f"{k}_current")
        if df is None:
            df = state.get(f"{k}_base")
        if isinstance(df, pd.DataFrame):
            tables[k] = df_to_obj(df)
    settings = {k: (list(v) if isinstance(v, tuple) else v) for k, v in state.items()
                if isinstance(k, str) and _is_setting(k) and _jsonable(v)}
    return {
        "format": FORMAT, "format_version": FORMAT_VERSION,
        "name": name, "saved": _dt.datetime.now().isoformat(timespec="seconds"),
        "statlab_version": STATLAB_VERSION, "software": _versions(),
        "note": "File di progetto StatLab: tabelle in 'tables', impostazioni dell'interfaccia in 'settings'. "
                "I risultati si ricalcolano dai dati all'apertura.",
        "tables": tables, "settings": dict(sorted(settings.items())),
    }


def dumps(obj: dict) -> bytes:
    return json.dumps(obj, ensure_ascii=False, indent=1).encode("utf-8")


def serialize(state, name: str = "progetto") -> bytes:
    return dumps(build(state, name))


def obj_hash(obj: dict) -> str:
    """Impronta di dati e impostazioni (senza data di salvataggio): serve a capire se qualcosa è cambiato."""
    core = {"tables": obj["tables"], "settings": obj["settings"]}
    return hashlib.sha1(json.dumps(core, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def content_hash(state) -> str:
    return obj_hash(build(state))


def deserialize(raw: bytes):
    try:
        obj = json.loads(raw.decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        raise ValueError("Il file non è un progetto StatLab leggibile.") from e
    if not isinstance(obj, dict) or obj.get("format") != FORMAT:
        raise ValueError("Il file non è un progetto StatLab.")
    if int(obj.get("format_version", 0)) > FORMAT_VERSION:
        raise ValueError("Il progetto è stato salvato con una versione più recente di StatLab: aggiorna il programma.")
    tables = {k: obj_to_df(v) for k, v in obj.get("tables", {}).items() if k in DATA_KEYS}
    settings = {k: v for k, v in obj.get("settings", {}).items() if _is_setting(k)}
    meta = {k: obj.get(k) for k in ("name", "saved", "statlab_version", "software")}
    return tables, settings, meta


# ------------------------------------------------------------------ salvataggio automatico

def autosave_path(session_id: str) -> Path:
    return AUTOSAVE_DIR / f"sessione_{session_id}.statlab"


def write_autosave(session_id: str, raw: bytes):
    try:
        AUTOSAVE_DIR.mkdir(exist_ok=True)
        p = autosave_path(session_id)
        tmp = p.with_suffix(".tmp")
        tmp.write_bytes(raw)
        tmp.replace(p)
        files = sorted(AUTOSAVE_DIR.glob("sessione_*.statlab"), key=lambda f: f.stat().st_mtime, reverse=True)
        for old in files[AUTOSAVE_KEEP:]:
            old.unlink(missing_ok=True)
    except OSError:
        pass  # il salvataggio automatico non deve mai bloccare il lavoro


def list_autosaves(exclude_session: str | None = None):
    if not AUTOSAVE_DIR.exists():
        return []
    files = sorted(AUTOSAVE_DIR.glob("sessione_*.statlab"), key=lambda f: f.stat().st_mtime, reverse=True)
    if exclude_session:
        files = [f for f in files if f != autosave_path(exclude_session)]
    return files
