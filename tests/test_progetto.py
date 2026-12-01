"""Salvataggio e apertura dei progetti StatLab."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import project  # noqa: E402


def test_andata_e_ritorno_tabelle():
    df = pd.DataFrame({"Gruppo": pd.array(["a", None, "c"], dtype="string"),
                       "Valore": [1.5, np.nan, 3.0], "Intero": [1, 2, 3]})
    back = project.obj_to_df(project.df_to_obj(df))
    assert back["Gruppo"].isna().tolist() == [False, True, False]
    assert np.allclose(back["Valore"], df["Valore"], equal_nan=True)
    assert back["Intero"].tolist() == [1.0, 2.0, 3.0]


def test_impostazioni_e_filtri():
    state = {"col_base": pd.DataFrame({"x": [1.0]}), "col_current": pd.DataFrame({"x": [2.0]}), "col_ver": 3,
             "col_nmode": "Fold change rispetto al controllo", "col_sel": ["A", "B"], "col_w": 10.0,
             "col_editor_3": {"edited_rows": {}}, "col_up": None, "col_paste": "testo", "col_b1": False,
             "colonne_dl_png": False, "proj_name": "x", "_session_id": "1", "nav": "🔢 Colonne"}
    obj = json.loads(project.serialize(state, "Prova"))
    assert obj["format"] == "statlab-project" and obj["name"] == "Prova"
    assert obj["tables"]["col"]["rows"] == [[2.0]]          # salvata la versione modificata
    assert set(obj["settings"]) == {"col_nmode", "col_sel", "col_w", "nav"}
    tables, settings, meta = project.deserialize(json.dumps(obj).encode())
    assert tables["col"].x.tolist() == [2.0] and settings["col_sel"] == ["A", "B"]


def test_file_non_valido():
    with pytest.raises(ValueError):
        project.deserialize(b"non sono un progetto")
    with pytest.raises(ValueError):
        project.deserialize(json.dumps({"format": "altro"}).encode())
    with pytest.raises(ValueError):
        project.deserialize(json.dumps({"format": "statlab-project", "format_version": 99}).encode())


def test_impronta_ignora_la_data():
    st1 = {"col_base": pd.DataFrame({"x": [1.0]}), "col_nmode": "Nessuna"}
    a, b = project.build(st1, "a"), project.build(st1, "b")
    assert project.obj_hash(a) == project.obj_hash(b)
    st1["col_nmode"] = "log10 dei valori"
    assert project.obj_hash(project.build(st1)) != project.obj_hash(a)
