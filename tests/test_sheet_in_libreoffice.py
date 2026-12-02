"""The English template works the way Claude uses it in claude.ai: Claude fills it with openpyxl,
recalculates it with LibreOffice 24.2 (the version there) and hands it back, so the player sees the
numbers. Every formula must survive the openpyxl save and compute in LibreOffice, and the counts the
sheet shows must be the optimizer's.

The recalculation test needs LibreOffice and a Python that imports uno; it is skipped without them,
unless WWM_REQUIRE_LIBREOFFICE=1 (the CI job that installs LibreOffice sets it)."""
import datetime
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
from fixture_paths import FIXTURE, HERE
from openpyxl import load_workbook

from wwm_planner.adapters import XlsxRepository, parse_counts
from wwm_planner.domain.counting import changes, diff, equipped_lines

TEMPLATE = Path(HERE).parent / "plantilla" / "wwm-builds-sheet.xlsx"
RECALCULATE_SCRIPT = Path(HERE) / "libreoffice_recalculate.py"
RECALCULATE_SECONDS = 300
# Excel stores every function newer than Excel 2010 with this prefix (TEXTJOIN, FILTER, XLOOKUP…).
# Without them the sheet works in any Excel the player may have (TEXTJOIN gave #NAME? in an older
# one), in Google Sheets and in LibreOffice 24.2. AGGREGATE (Excel 2010) is not in LibreOffice 24.2.
NEWER_FUNCTION_PREFIX = "_XLFN."
UNSUPPORTED_FUNCTIONS = ("AGGREGATE(",)
DYNAMIC_ARRAY_METADATA = "xl/metadata.xml"
WINDOWS_PROGRAM = Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "LibreOffice" / "program"
LINUX_UNO_PYTHON = "/usr/bin/python3"

# Layout of the English template (the reader maps it by header; these are its fixed places).
SUMMARY_FIRST_ROW, SUMMARY_CHANGES_COLUMN, SUMMARY_CHECK_COLUMN = 4, 4, 7
SUMMARY_EXTRA_COLUMN, SUMMARY_MISSING_COLUMN = 5, 6
INVENTORY_FIRST_PROFILE_COLUMN = 11
FIRST_LINE_COLUMN, LINE_R_COLUMN, RELAY_COLUMN = 5, 10, 4
BUILDS_BLOCK_ROWS, BUILDS_FIRST_PIECE_ROW, BUILDS_PIECE_ROWS, BUILDS_FIRST_STEP_ROW = 18, 3, 10, 14
STEPS_FOR, STEPS_STATUS, STEPS_PIECE, STEPS_LINE_R, STEPS_LOOKING_FOR, STEPS_RETUNED, STEPS_NUMBER = 1, 2, 4, 5, 6, 9, 10
COMPARISON_PROFILE_CELL = "B1"
NO_PENDING_STEPS = "No pending steps"
PENDING_STEP = {"number": 7, "piece": "Bracer P", "line": "Min Phys", "looking_for": "Max Phys"}


def every_formula(workbook):
    for sheet in workbook.worksheets:
        for cell in (c for row in sheet.iter_rows() for c in row):
            text = getattr(cell.value, "text", cell.value)
            if isinstance(text, str) and text.startswith("="):
                yield sheet.title, cell.coordinate, text


def test_the_template_uses_no_function_newer_than_excel_2010_or_missing_in_libreoffice():
    offending = [(tab, coordinate) for tab, coordinate, text in every_formula(load_workbook(TEMPLATE))
                 if NEWER_FUNCTION_PREFIX in text.upper()
                 or any(function in text.upper() for function in UNSUPPORTED_FUNCTIONS)]
    assert offending == []


def test_the_template_has_no_dynamic_arrays_an_openpyxl_save_would_drop():
    with zipfile.ZipFile(TEMPLATE) as template:
        assert DYNAMIC_ARRAY_METADATA not in template.namelist()


# --- The recalculation in LibreOffice ---------------------------------------------------------

def imports_uno(python):
    return subprocess.run([python, "-c", "import uno"], capture_output=True).returncode == 0


def find_libreoffice():
    """(soffice, a Python that imports uno), or None."""
    soffice = os.environ.get("WWM_SOFFICE") or shutil.which("soffice") or WINDOWS_PROGRAM / "soffice.exe"
    candidates = [os.environ.get("WWM_LIBREOFFICE_PYTHON"), WINDOWS_PROGRAM / "python.exe", LINUX_UNO_PYTHON]
    python = next((str(c) for c in candidates if c and Path(c).exists() and imports_uno(str(c))), None)
    return (str(soffice), python) if Path(soffice).exists() and python else None


@pytest.fixture(scope="module")
def libreoffice():
    found = find_libreoffice()
    if found is None:
        if os.environ.get("WWM_REQUIRE_LIBREOFFICE") == "1":
            pytest.fail("LibreOffice, or a Python that imports uno, was not found")
        pytest.skip("LibreOffice is not installed")
    return found


def fill_template(inventory, path):
    """What Claude does: the player's profiles, guides, pieces and one pending step, with openpyxl,
    and the yellow cells (Comparison shows #N/A until its B1 names a profile)."""
    workbook = load_workbook(TEMPLATE)
    summary, pieces, guides, steps = (workbook[tab] for tab in ("Summary", "Inventory", "Guides", "Steps"))
    guide_rows = {guides.cell(row, 1).value: row for row in range(2, guides.max_row + 1)}
    for offset, profile in enumerate(inventory.profiles):
        summary.cell(SUMMARY_FIRST_ROW + offset, 1).value = profile.name
        for line, count in profile.guide.items():
            guides.cell(guide_rows[line], 2 + offset).value = count
    for row, piece in enumerate(inventory.pieces.values(), start=2):
        pieces.cell(row, 1).value = piece.name
        pieces.cell(row, 2).value = piece.slot
        pieces.cell(row, RELAY_COLUMN).value = "Yes" if piece.relayed else "No"
        for index, line in enumerate(piece.lines):
            pieces.cell(row, FIRST_LINE_COLUMN + index).value = line
        pieces.cell(row, LINE_R_COLUMN).value = piece.retuned_line
        for offset, profile in enumerate(inventory.profiles):
            pieces.cell(row, INVENTORY_FIRST_PROFILE_COLUMN + offset).value = piece.name in profile.equipped
    step = {STEPS_FOR: inventory.profiles[1].name, STEPS_STATUS: "Pending", STEPS_PIECE: PENDING_STEP["piece"],
            STEPS_LINE_R: PENDING_STEP["line"], STEPS_LOOKING_FOR: PENDING_STEP["looking_for"],
            STEPS_RETUNED: datetime.datetime(2026, 1, 1), STEPS_NUMBER: PENDING_STEP["number"]}
    for column, value in step.items():
        steps.cell(2, column).value = value
    workbook["Comparison"][COMPARISON_PROFILE_CELL] = inventory.profiles[0].name
    workbook.save(path)


@pytest.fixture(scope="module")
def recalculated(libreoffice, tmp_path_factory):
    soffice, uno_python = libreoffice
    folder = tmp_path_factory.mktemp("libreoffice")
    inventory = XlsxRepository(FIXTURE).load()
    filled, output = folder / "filled.xlsx", folder / "recalculated.xlsx"
    fill_template(inventory, filled)
    subprocess.run([uno_python, str(RECALCULATE_SCRIPT), soffice, str(filled), str(output)],
                   check=True, timeout=RECALCULATE_SECONDS)
    return inventory, load_workbook(output, data_only=True), load_workbook(filled)


def test_no_formula_gives_an_error_after_the_recalculation(recalculated):
    _, values, formulas = recalculated
    errors = [(tab, coordinate, values[tab][coordinate].value) for tab, coordinate, _ in every_formula(formulas)
              if str(values[tab][coordinate].value).startswith("#")]
    assert errors == []


def test_the_summary_counts_the_changes_extra_and_missing_the_optimizer_counts(recalculated):
    inventory, values, _ = recalculated
    summary = values["Summary"]
    for offset, profile in enumerate(inventory.profiles):
        row = SUMMARY_FIRST_ROW + offset
        lines = equipped_lines(profile.equipped, inventory.pieces)
        expected = changes(lines, profile.guide)
        assert summary.cell(row, SUMMARY_CHANGES_COLUMN).value == expected, profile.name
        assert summary.cell(row, SUMMARY_CHECK_COLUMN).value == "OK", profile.name
        assert parse_counts(summary.cell(row, SUMMARY_EXTRA_COLUMN).value, "Summary") == {
            line: count for line, count in diff(lines, profile.guide).items() if count > 0}, profile.name
        assert parse_counts(summary.cell(row, SUMMARY_MISSING_COLUMN).value, "Summary") == {
            line: -count for line, count in diff(lines, profile.guide).items() if count < 0}, profile.name


def builds_block(values, offset):
    return values["Builds"], 1 + offset * BUILDS_BLOCK_ROWS


def test_each_build_lists_the_pieces_its_profile_equips(recalculated):
    inventory, values, _ = recalculated
    for offset, profile in enumerate(inventory.profiles):
        builds, top = builds_block(values, offset)
        first = top + BUILDS_FIRST_PIECE_ROW - 1
        shown = [builds.cell(row, 1).value for row in range(first, first + BUILDS_PIECE_ROWS)]
        assert builds.cell(top, 1).value == profile.name
        assert sorted(name for name in shown if name) == sorted(profile.equipped), profile.name


def test_a_pending_step_shows_only_in_the_build_it_is_for(recalculated):
    inventory, values, _ = recalculated
    for offset, profile in enumerate(inventory.profiles):
        builds, top = builds_block(values, offset)
        step_row = top + BUILDS_FIRST_STEP_ROW - 1
        shown = [builds.cell(step_row, column).value for column in (1, 2, 3, 4)]
        if offset == 1:
            assert shown == [str(PENDING_STEP["number"]), PENDING_STEP["piece"], PENDING_STEP["line"],
                             PENDING_STEP["looking_for"]]
        else:
            assert shown[0] == NO_PENDING_STEPS, profile.name
