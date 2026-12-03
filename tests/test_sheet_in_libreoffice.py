"""The English template works the way Claude uses it in claude.ai: Claude fills it with openpyxl,
recalculates it with LibreOffice 24.2 (the version there), reads it with the optimizer and hands it
back, so the player sees the numbers. Every formula must survive the openpyxl save and compute in
LibreOffice, the counts the sheet shows must be the optimizer's, and the optimizer must read the
recalculated sheet (its profile headers are formulas).

The recalculation tests need LibreOffice and a Python that imports uno; they are skipped without
them, unless WWM_REQUIRE_LIBREOFFICE=1 (the CI job that installs LibreOffice sets it)."""
import os
import shutil
import subprocess
import zipfile
from pathlib import Path
from typing import Iterator

import pytest
from fixture_paths import FIXTURE, HERE
from make_fixture import MARKS, ORDER
from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet
from template_filling import (
    PENDING_STEP,
    PENDING_STEP_PROFILE,
    SUMMARY_FIRST_ROW,
    TEMPLATE,
    fill_template,
)

from wwm_planner.adapters import XlsxRepository, parse_counts
from wwm_planner.domain.counting import changes, diff, equipped_lines
from wwm_planner.domain.inventory import Inventory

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

# What the template computes, by place.
SUMMARY_CHANGES_COLUMN, SUMMARY_EXTRA_COLUMN, SUMMARY_MISSING_COLUMN, SUMMARY_CHECK_COLUMN = 4, 5, 6, 7
SUMMARY_CHECK_OK = "OK"
BUILDS_BLOCK_ROWS, BUILDS_FIRST_PIECE_ROW, BUILDS_PIECE_ROWS, BUILDS_FIRST_STEP_ROW = 18, 3, 10, 14
BUILDS_STEP_COLUMNS = 4   # Pending step, Piece, Line to change, Looking for
NO_PENDING_STEPS = "No pending steps"
ERROR_PREFIX = "#"

Recalculated = tuple[Inventory, Workbook, Workbook, Path]


def every_formula(workbook: Workbook) -> Iterator[tuple[str, str, str]]:
    for sheet in workbook.worksheets:
        for cell in (c for row in sheet.iter_rows() for c in row):
            text = getattr(cell.value, "text", cell.value)
            if isinstance(text, str) and text.startswith("="):
                yield sheet.title, cell.coordinate, text


def test_the_template_uses_no_function_newer_than_excel_2010_or_missing_in_libreoffice():
    formulas = list(every_formula(load_workbook(TEMPLATE)))
    assert formulas
    offending = [(tab, coordinate) for tab, coordinate, text in formulas
                 if NEWER_FUNCTION_PREFIX in text.upper()
                 or any(function in text.upper() for function in UNSUPPORTED_FUNCTIONS)]
    assert offending == []


def test_the_template_has_no_dynamic_arrays_an_openpyxl_save_would_drop():
    with zipfile.ZipFile(TEMPLATE) as template:
        assert DYNAMIC_ARRAY_METADATA not in template.namelist()


# --- The recalculation in LibreOffice ---------------------------------------------------------

def imports_uno(python: str) -> bool:
    return subprocess.run([python, "-c", "import uno"], capture_output=True).returncode == 0


def find_libreoffice() -> tuple[str, str] | None:
    """(soffice, a Python that imports uno), or None."""
    soffice = os.environ.get("WWM_SOFFICE") or shutil.which("soffice") or WINDOWS_PROGRAM / "soffice.exe"
    candidates = [os.environ.get("WWM_LIBREOFFICE_PYTHON"), WINDOWS_PROGRAM / "python.exe", LINUX_UNO_PYTHON]
    python = next((str(c) for c in candidates if c and Path(c).exists() and imports_uno(str(c))), None)
    return (str(soffice), python) if Path(soffice).exists() and python else None


@pytest.fixture(scope="module")
def libreoffice() -> tuple[str, str]:
    found = find_libreoffice()
    if found is None:
        if os.environ.get("WWM_REQUIRE_LIBREOFFICE") == "1":
            pytest.fail("LibreOffice, or a Python that imports uno, was not found")
        pytest.skip("LibreOffice is not installed")
    return found


@pytest.fixture(scope="module")
def recalculated(libreoffice, tmp_path_factory) -> Recalculated:
    """(the inventory written, the recalculated values, the filled formulas, the recalculated file)."""
    soffice, uno_python = libreoffice
    folder = tmp_path_factory.mktemp("libreoffice")
    inventory = XlsxRepository(FIXTURE).load()
    filled, output = folder / "filled.xlsx", folder / "recalculated.xlsx"
    fill_template(inventory, filled)
    subprocess.run([uno_python, str(RECALCULATE_SCRIPT), soffice, str(filled), str(output)],
                   check=True, timeout=RECALCULATE_SECONDS)
    return inventory, load_workbook(output, data_only=True), load_workbook(filled), output


def test_no_formula_gives_an_error_after_the_recalculation(recalculated):
    _, values, filled, _ = recalculated
    formulas = list(every_formula(filled))
    assert formulas
    errors = [(tab, coordinate, values[tab][coordinate].value) for tab, coordinate, _ in formulas
              if str(values[tab][coordinate].value).startswith(ERROR_PREFIX)]
    assert errors == []


def test_the_optimizer_reads_the_recalculated_sheet_as_it_was_written(recalculated):
    """The flow SKILL.md follows: the profile names in the Guides and Inventory headers are
    formulas, so the reader depends on the recalculation. Profiles and equipped pieces are
    compared with make_fixture's own data, not with another reading of the sheet, so a reader bug
    cannot hide on both sides."""
    written, _, _, output = recalculated
    read = XlsxRepository(str(output)).load()
    assert [p.name for p in read.profiles] == ORDER
    for read_profile, written_profile in zip(read.profiles, written.profiles):
        assert sorted(read_profile.equipped) == sorted(MARKS[read_profile.name]), read_profile.name
        assert dict(read_profile.guide) == dict(written_profile.guide), written_profile.name
    assert {name: (p.slot, p.lines, p.relayed, p.retuned_line) for name, p in read.pieces.items()} == \
        {name: (p.slot, p.lines, p.relayed, p.retuned_line) for name, p in written.pieces.items()}


def test_the_summary_counts_the_changes_extra_and_missing_the_optimizer_counts(recalculated):
    inventory, values, _, _ = recalculated
    summary = values["Summary"]
    for offset, profile in enumerate(inventory.profiles):
        row = SUMMARY_FIRST_ROW + offset
        lines = equipped_lines(profile.equipped, inventory.pieces)
        difference = diff(lines, profile.guide)
        assert summary.cell(row, SUMMARY_CHANGES_COLUMN).value == changes(lines, profile.guide), profile.name
        assert summary.cell(row, SUMMARY_CHECK_COLUMN).value == SUMMARY_CHECK_OK, profile.name
        assert parse_counts(summary.cell(row, SUMMARY_EXTRA_COLUMN).value, "Summary") == {
            line: count for line, count in difference.items() if count > 0}, profile.name
        assert parse_counts(summary.cell(row, SUMMARY_MISSING_COLUMN).value, "Summary") == {
            line: -count for line, count in difference.items() if count < 0}, profile.name


def builds_block(values: Workbook, offset: int) -> tuple[Worksheet, int]:
    """The Builds tab and the first row of the block of the profile at this position."""
    return values["Builds"], 1 + offset * BUILDS_BLOCK_ROWS


def test_each_build_lists_the_pieces_its_profile_equips(recalculated):
    inventory, values, _, _ = recalculated
    for offset, profile in enumerate(inventory.profiles):
        builds, top = builds_block(values, offset)
        first = top + BUILDS_FIRST_PIECE_ROW - 1
        shown = [builds.cell(row, 1).value for row in range(first, first + BUILDS_PIECE_ROWS)]
        assert builds.cell(top, 1).value == profile.name
        assert sorted(name for name in shown if name) == sorted(profile.equipped), profile.name


def test_a_pending_step_shows_only_in_the_build_it_is_for(recalculated):
    inventory, values, _, _ = recalculated
    for offset, profile in enumerate(inventory.profiles):
        builds, top = builds_block(values, offset)
        step_row = top + BUILDS_FIRST_STEP_ROW - 1
        shown = [builds.cell(step_row, column).value for column in range(1, BUILDS_STEP_COLUMNS + 1)]
        if offset == PENDING_STEP_PROFILE:
            assert shown == [str(PENDING_STEP["number"]), PENDING_STEP["piece"], PENDING_STEP["line"],
                             PENDING_STEP["looking_for"]]
        else:
            assert shown[0] == NO_PENDING_STEPS, profile.name


# A LibreOffice that dies while starting must fail fast and say so, not wait the whole startup
# timeout: the script is given a Python as "soffice", which rejects LibreOffice's options and exits.
FAST_FAILURE_SECONDS = 60


def test_the_recalculation_stops_at_once_when_libreoffice_exits_while_starting(libreoffice, tmp_path):
    _, uno_python = libreoffice
    run = subprocess.run([uno_python, str(RECALCULATE_SCRIPT), uno_python, str(TEMPLATE),
                          str(tmp_path / "never.xlsx")], capture_output=True, text=True,
                         timeout=FAST_FAILURE_SECONDS)
    assert run.returncode != 0
    assert "LibreOffice exited with code" in run.stderr
