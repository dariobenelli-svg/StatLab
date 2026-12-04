"""
StatLab, piano di analisi.

Il piano raccoglie, prima di mostrare qualsiasi risultato, quello che l'utente ha deciso: la descrizione
dell'esperimento, le risposte della pagina «Scegli l'analisi», le impostazioni dell'analisi (disegno, test,
correzione, confronti) e un'impronta dei dati. L'utente lo scarica in Excel, lo controlla e lo accetta; solo
dopo StatLab calcola i risultati. Se in seguito dati o impostazioni cambiano, le differenze vengono mostrate e
la nuova scelta diventa una nuova versione del piano: le versioni precedenti non si cancellano.

Il modulo non dipende da Streamlit: riceve i valori già letti dall'interfaccia e una funzione di traduzione.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import io
import json

import pandas as pd

import project


def _plain(v):
    """Valore delle impostazioni in forma salvabile (JSON)."""
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if hasattr(v, "item"):
        v = v.item()
    return v


def fingerprint(df: pd.DataFrame | None) -> str:
    """Impronta SHA-256 della tabella dei dati: cambia se cambia anche una sola cella."""
    if df is None:
        return ""
    obj = project.df_to_obj(df)
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def make(section: str, fields, data: pd.DataFrame | None, description: str = "", wizard=(),
         version: str = project.STATLAB_VERSION) -> dict:
    """fields: elenco di (chiave, etichetta, valore); wizard: elenco di (domanda, risposta)."""
    return {
        "section": section,
        "description": (description or "").strip(),
        "wizard": [[q, a] for q, a in wizard],
        "fields": [[k, lab, _plain(v)] for k, lab, v in fields],
        "data_rows": 0 if data is None else int(data.shape[0]),
        "data_columns": [] if data is None else [str(c) for c in data.columns],
        "data_sha256": fingerprint(data),
        "statlab_version": version,
        "accepted": None,
    }


def accept(p: dict, when: _dt.datetime | None = None) -> dict:
    out = dict(p)
    out["accepted"] = (when or _dt.datetime.now()).isoformat(timespec="seconds")
    return out


def load_history(raw) -> list:
    try:
        hist = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        return []
    return hist if isinstance(hist, list) else []


def dump_history(hist: list) -> str:
    return json.dumps(hist, ensure_ascii=False)


def _show(v, tr) -> str:
    if v is None or v == "":
        return "—"
    if isinstance(v, bool):
        return tr("sì") if v else tr("no")
    if isinstance(v, list):
        return "; ".join(_show(x, tr) for x in v) if v else "—"
    if isinstance(v, float):
        return f"{v:g}"
    return tr(str(v))


def differences(old: dict, new: dict, tr=lambda s: s) -> list[str]:
    """Che cosa è cambiato tra due versioni del piano, in frasi brevi."""
    out = []
    if old.get("data_sha256") != new.get("data_sha256"):
        out.append(tr("I dati sono cambiati ({a} righe prima, {b} ora).").format(
            a=old.get("data_rows", "?"), b=new.get("data_rows", "?")))
    of = {k: (lab, v) for k, lab, v in old.get("fields", [])}
    nf = {k: (lab, v) for k, lab, v in new.get("fields", [])}
    for k, (lab, v) in nf.items():
        if k not in of:
            out.append(f"{tr(lab)}: {tr('aggiunto')} ({_show(v, tr)})")
        elif of[k][1] != v:
            out.append(f"{tr(lab)}: {_show(of[k][1], tr)} → {_show(v, tr)}")
    for k, (lab, v) in of.items():
        if k not in nf:
            out.append(f"{tr(lab)}: {tr('non più usato')} ({_show(v, tr)})")
    if (old.get("description") or "") != (new.get("description") or ""):
        out.append(tr("La descrizione dell'esperimento è cambiata."))
    return out


def summary_rows(p: dict, tr=lambda s: s) -> list[tuple[str, str]]:
    """Il piano come elenco di righe (voce, valore), per lo schermo e per il foglio Excel."""
    rows = [(tr("Stato"), tr("Accettato il {d}").format(d=p["accepted"].replace("T", " "))
             if p.get("accepted") else tr("Proposto, non ancora accettato")),
            (tr("Sezione"), tr(p.get("section", ""))),
            (tr("Versione di StatLab"), str(p.get("statlab_version", ""))),
            (tr("Descrizione dell'esperimento e obiettivo"), p.get("description") or "—")]
    if p.get("wizard"):
        rows.append(("", ""))
        rows.append((tr("Risposte della pagina «Scegli l'analisi»"), ""))
        rows += [(q, a) for q, a in p["wizard"]]
    rows.append(("", ""))
    rows.append((tr("Impostazioni dell'analisi"), ""))
    rows += [(tr(lab), _show(v, tr)) for _, lab, v in p.get("fields", [])]
    rows.append(("", ""))
    rows.append((tr("Dati"), ""))
    rows.append((tr("Righe della tabella"), str(p.get("data_rows", ""))))
    rows.append((tr("Colonne"), ", ".join(p.get("data_columns", []))))
    rows.append((tr("Impronta dei dati (SHA-256)"), p.get("data_sha256", "")))
    return rows


NOTES = [
    "Questo file registra il piano di analisi prima che StatLab mostri i risultati.",
    "Il foglio «Dati» contiene la tabella esattamente come è stata analizzata. L'impronta SHA-256 è calcolata su "
    "quella tabella: se cambia anche una sola cella, l'impronta cambia.",
    "Se dati o impostazioni cambiano dopo l'accettazione, StatLab lo segnala e la nuova scelta diventa una nuova "
    "versione: il foglio «Versioni» le elenca tutte, con le differenze.",
    "I confronti pianificati sono validi solo se sono stati scelti prima di vedere i risultati: conviene "
    "conservare questo file insieme al quaderno di laboratorio.",
]


def _sheet(writer, name, df, widths):
    df.to_excel(writer, sheet_name=name, index=False)
    ws = writer.sheets[name]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    from openpyxl.styles import Alignment, Font
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        if row[0].value and (len(row) < 2 or row[1].value in (None, "")):
            row[0].font = Font(bold=True)


def to_excel(current: dict, data: pd.DataFrame | None, history=(), tr=lambda s: s) -> bytes:
    """Il piano in Excel: fogli Piano, Dati, Versioni (se ce ne sono) e Note."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        rows = summary_rows(current, tr)
        _sheet(w, tr("Piano")[:31], pd.DataFrame(rows, columns=[tr("Voce"), tr("Valore")]), [48, 80])
        if data is not None:
            data.to_excel(w, sheet_name=tr("Dati")[:31], index=False)
        if history:
            vrows = []
            for i, h in enumerate(history, 1):
                diffs = differences(history[i - 2], h, tr) if i > 1 else [tr("Prima versione")]
                vrows.append((i, (h.get("accepted") or "").replace("T", " "), h.get("data_sha256", "")[:16],
                              "\n".join(diffs) or "—"))
            _sheet(w, tr("Versioni")[:31], pd.DataFrame(vrows, columns=[
                tr("Versione"), tr("Accettata il"), tr("Impronta dei dati"), tr("Differenze dalla precedente")]),
                [10, 20, 20, 80])
        _sheet(w, tr("Note")[:31], pd.DataFrame({tr("Note"): [tr(n) for n in NOTES]}), [110])
    return buf.getvalue()
