"""Bad data: clear errors, never a made-up answer."""
import os
from dataclasses import replace

import openpyxl
import pytest
from fixture_paths import FIXTURE

from wwm_planner.adapters import XlsxRepository, parse_counts
from wwm_planner.domain import DataError, Piece, Profile
from wwm_planner.verification import BuildVerifier


def test_guide_that_does_not_add_up_to_40(sample_sheet):
    pieces, profiles, _ = sample_sheet
    bad = replace(profiles[0], guide={**profiles[0].guide, "Power": profiles[0].guide["Power"] + 1})
    with pytest.raises(DataError, match="adds up to 41"):
        BuildVerifier().verify(pieces, [bad] + profiles[1:])


def test_misspelled_line(sample_sheet):
    pieces, profiles, _ = sample_sheet
    p = dict(pieces)
    p["Bracer A"] = replace(p["Bracer A"], lines=("Powr",) + p["Bracer A"].lines[1:])
    with pytest.raises(DataError, match="Powr"):
        BuildVerifier().verify(p, profiles)


def test_profile_with_an_unmarked_slot(sample_sheet):
    pieces, profiles, _ = sample_sheet
    bad = replace(profiles[0], equipped=profiles[0].equipped[:7])
    with pytest.raises(DataError, match="7 equipped pieces"):
        BuildVerifier().verify(pieces, [bad])


def test_marked_piece_that_does_not_exist(sample_sheet):
    pieces, profiles, _ = sample_sheet
    bad = replace(profiles[0], equipped=profiles[0].equipped[:7] + ("Bracer Z",))
    with pytest.raises(DataError, match="Bracer Z"):
        BuildVerifier().verify(pieces, [bad])


def test_piece_with_four_lines():
    with pytest.raises(DataError, match="4 lines"):
        Piece("X", "Disc", ("Max Phys", "Power", "Crit", "Agility"))


def test_r_on_line_1_is_an_error():
    with pytest.raises(DataError):
        Piece("X", "Disc", ("Max Phys", "Max Phys", "Power", "Crit", "Agility"), retuned_line=1)


def test_unknown_slot():
    with pytest.raises(DataError, match="slot"):
        Piece("X", "Ring", ("Max Phys", "Power", "Crit", "Agility", "Min Phys"))


def test_unreachable_crit_is_listed_short_not_refused(sample_sheet):
    """17 Crit: options short of Crit are listed instead of refused, next to the one that
    reaches it only by losing godstats (R-VER-05)."""
    pieces, profiles, _ = sample_sheet
    guide = dict(profiles[0].guide)
    guide["Max Phys"] -= 8
    guide["Crit"] += 8
    [result] = BuildVerifier().verify(pieces, [replace(profiles[0], guide=guide)]).profiles
    shortfalls = {(a.score.crit_precision_short > 0, a.score.godstat_lines_lost > 0)
                  for a in result.alternatives}
    assert {(True, False), (False, True)} <= shortfalls


def test_reader_missing_column(tmp_path):
    wb = openpyxl.load_workbook(FIXTURE)
    wb["Inventario"].cell(1, 10).value = "Linea R"   # misspelled
    path = os.path.join(tmp_path, "bad.xlsx"); wb.save(path)
    with pytest.raises(DataError, match="Línea R"):
        XlsxRepository(path).load()


def test_reader_duplicate_piece(tmp_path):
    wb = openpyxl.load_workbook(FIXTURE)
    ws = wb["Inventario"]
    ws.cell(3, 1).value = ws.cell(2, 1).value
    path = os.path.join(tmp_path, "bad.xlsx"); wb.save(path)
    with pytest.raises(DataError, match="Duplicate"):
        XlsxRepository(path).load()


def test_parse_counts():
    assert parse_counts("1 Agility, 1 Max Formless / Max Stonesplit, 1 All Martial") == {
        "Agility": 1, "Max Formless / Max Stonesplit": 1, "All Martial": 1}
    assert parse_counts(None) == {}
    with pytest.raises(DataError):
        parse_counts("Agility")


def test_file_that_is_not_a_spreadsheet(tmp_path):
    path = os.path.join(tmp_path, "notes.md")
    with open(path, "w", encoding="utf-8") as file:
        file.write("not a sheet")
    with pytest.raises(DataError, match="export the sheet as .xlsx"):
        XlsxRepository(path).load()


def test_command_line_prints_the_report(capsys):
    from wwm_planner.__main__ import main
    assert main([FIXTURE]) == 0
    assert "## 1. Jade PvE: today 1 → possible 1 · guaranteed 1" in capsys.readouterr().out


def test_command_line_reports_bad_data_without_a_traceback(tmp_path, capsys):
    from wwm_planner.__main__ import EXIT_BAD_DATA, EXIT_USAGE, main
    wb = openpyxl.load_workbook(FIXTURE)
    ws = wb["Inventario"]
    ws.cell(3, 1).value = ws.cell(2, 1).value
    path = os.path.join(tmp_path, "bad.xlsx"); wb.save(path)
    assert main([path]) == EXIT_BAD_DATA
    assert capsys.readouterr().err.startswith("Error: Duplicate piece")
    assert main([]) == EXIT_USAGE


def test_command_line_errors_keep_accents_on_any_console(tmp_path):
    """30/11: stdout was UTF-8 but stderr used the console code page, so on Windows an error
    naming the Guías tab printed "Gu�as". Both streams are UTF-8 now."""
    import subprocess
    import sys
    wb = openpyxl.load_workbook(FIXTURE)
    del wb["Guías"]
    path = os.path.join(tmp_path, "no_guides.xlsx"); wb.save(path)
    environment = {key: value for key, value in os.environ.items()
                   if key not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    run = subprocess.run([sys.executable, "-m", "wwm_planner", path], capture_output=True,
                         env={**environment, "PYTHONIOENCODING": "cp850"})
    assert "The sheet has no Guías tab" in run.stderr.decode("utf-8")
