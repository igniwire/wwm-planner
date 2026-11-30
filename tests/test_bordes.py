"""Datos mal cargados: errores claros, nunca una respuesta inventada."""
import os
from dataclasses import replace

import openpyxl
import pytest
from conftest import FIXTURE

from load_xlsx import load, parse_counts
from wwm_planner.domain import DataError, NoSolution, Piece, Profile
from wwm_planner.verification import BuildVerifier


def test_guia_que_no_suma_40(hoja):
    pieces, profiles, _ = hoja
    malo = replace(profiles[0], guide={**profiles[0].guide, "Power": profiles[0].guide["Power"] + 1})
    with pytest.raises(DataError, match="adds up to 41"):
        BuildVerifier().verify(pieces, [malo] + profiles[1:])


def test_linea_mal_escrita(hoja):
    pieces, profiles, _ = hoja
    p = dict(pieces)
    p["Bracer A"] = replace(p["Bracer A"], lines=("Powr",) + p["Bracer A"].lines[1:])
    with pytest.raises(DataError, match="Powr"):
        BuildVerifier().verify(p, profiles)


def test_perfil_con_slot_sin_marcar(hoja):
    pieces, profiles, _ = hoja
    malo = replace(profiles[0], equipped=profiles[0].equipped[:7])
    with pytest.raises(DataError, match="7 equipped pieces"):
        BuildVerifier().verify(pieces, [malo])


def test_pieza_marcada_que_no_existe(hoja):
    pieces, profiles, _ = hoja
    malo = replace(profiles[0], equipped=profiles[0].equipped[:7] + ("Bracer Z",))
    with pytest.raises(DataError, match="Bracer Z"):
        BuildVerifier().verify(pieces, [malo])


def test_pieza_con_cuatro_lineas():
    with pytest.raises(DataError, match="4 lines"):
        Piece("X", "Disc", ("Max Phys", "Power", "Crit", "Agility"))


def test_slot_desconocido():
    with pytest.raises(DataError, match="slot"):
        Piece("X", "Anillo", ("Max Phys", "Power", "Crit", "Agility", "Min Phys"))


def test_guia_imposible_da_nosolution(hoja):
    pieces, profiles, _ = hoja
    g = dict(profiles[0].guide)
    g["Max Phys"] -= 8
    g["Crit"] += 8          # 17 Crit: no hay forma de llegar
    with pytest.raises(NoSolution, match="Crit"):
        BuildVerifier().verify(pieces, [replace(profiles[0], guide=g)])


def test_lector_columna_faltante(tmp_path):
    wb = openpyxl.load_workbook(FIXTURE)
    wb["Inventario"].cell(1, 10).value = "Linea R"   # mal escrita
    path = os.path.join(tmp_path, "mala.xlsx"); wb.save(path)
    with pytest.raises(DataError, match="Línea R"):
        load(path)


def test_lector_pieza_repetida(tmp_path):
    wb = openpyxl.load_workbook(FIXTURE)
    ws = wb["Inventario"]
    ws.cell(3, 1).value = ws.cell(2, 1).value
    path = os.path.join(tmp_path, "mala.xlsx"); wb.save(path)
    with pytest.raises(DataError, match="repetida"):
        load(path)


def test_parse_counts():
    assert parse_counts("1 Agility, 1 Max Formless / Max Stonesplit, 1 All Martial") == {
        "Agility": 1, "Max Formless / Max Stonesplit": 1, "All Martial": 1}
    assert parse_counts(None) == {}
    with pytest.raises(DataError):
        parse_counts("Agility")
