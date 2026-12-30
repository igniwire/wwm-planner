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
from collections import Counter
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from exported_sheet import export_file
from fixture_paths import FIXTURE, HERE, TEMPLATE
from make_fixture import MARKS, ORDER, PATHS
from template_filling import (
    GUIDES_FIRST_PROFILE_COLUMN,
    INVENTORY_FIRST_PROFILE_COLUMN,
    PENDING_STEP,
    PENDING_STEP_PROFILES,
    PROFILE_SLOTS,
    SUMMARY_FIRST_ROW,
    fill_template,
)
from wwm_planner.adapters import XlsxRepository, parse_counts
from wwm_planner.adapters.sheet_texts import CHECK_PATH
from wwm_planner.adapters.xlsx_resize import resize_sheet
from wwm_planner.domain import Piece, Profile
from wwm_planner.domain.counting import changes, diff, equipped_lines
from wwm_planner.domain.inventory import Inventory
from wwm_planner.domain.lines import BASE_GUIDE_ROWS, count_key
from wwm_planner.reporting import ReportPresenter
from wwm_planner.solving.milp_solver import MilpSolver
from wwm_planner.verification import BuildVerifier

# With xdist (--dist loadgroup), the tests that share a recalculated sheet run in one process, so
# each sheet is recalculated once.
ON_THE_SAMPLE = pytest.mark.xdist_group("libreoffice: sample")
ON_FEWER_PROFILES = pytest.mark.xdist_group("libreoffice: fewer profiles")
ON_THE_SWORD_BUILD = pytest.mark.xdist_group("libreoffice: sword")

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
SUMMARY_LINE_HEADER_ROW, SUMMARY_LINE_FIRST_COLUMN = 15, 2   # the line-by-line table's profile headers
GUIDES_TOTAL_ROW = 32
COMPARISON_FIRST_ROW, COMPARISON_LINES = 8, 30
# Fewer profiles than the template's slots, so some slots stay without a name.
FEWER_PROFILES = 5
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


def fill_and_recalculate(libreoffice: tuple[str, str], inventory: Inventory,
                         folder: Path, compared: int = 0) -> Recalculated:
    """(the inventory written, the recalculated values, the filled formulas, the recalculated file)."""
    soffice, uno_python = libreoffice
    filled, output = folder / "filled.xlsx", folder / "recalculated.xlsx"
    fill_template(inventory, filled, compared=compared)
    subprocess.run([uno_python, str(RECALCULATE_SCRIPT), soffice, str(filled), str(output)],
                   check=True, timeout=RECALCULATE_SECONDS)
    return inventory, load_workbook(output, data_only=True), load_workbook(filled), output


@pytest.fixture(scope="module")
def recalculated(libreoffice, tmp_path_factory) -> Recalculated:
    return fill_and_recalculate(libreoffice, XlsxRepository(FIXTURE).load(),
                                tmp_path_factory.mktemp("libreoffice"))


@pytest.fixture(scope="module")
def recalculated_with_fewer_profiles(libreoffice, tmp_path_factory) -> Recalculated:
    """A player with fewer profiles than the template's slots: the unused slots have no name."""
    sample = XlsxRepository(FIXTURE).load()
    inventory = Inventory(sample.pieces, sample.profiles[:FEWER_PROFILES])
    return fill_and_recalculate(libreoffice, inventory, tmp_path_factory.mktemp("fewer"))


SWORD_PROFILE, SWORD_PIECE, MO_BLADE_PIECE = "Sword PvE", "Sword · S", "Mo Blade · T"
ARMOR_OF = "Tanque PvE"
SWORD_LINES = ("Max Formless", "Power", "Crit", "Min Formless", "Art of Sword DMG Boost")
SWORD_PATH = "Bellstrike"


def sword_and_spear_inventory() -> Inventory:
    """The sample with a Sword + Spear build in its last slot: the Tanque PvE armor and Spear, a
    new Sword with Art of Sword DMG Boost (a template godstat since the generic catalog) and both
    Formless lines, which the guide asks for as Max and Min Bellstrike, its path; and a
    guide that asks for one more Crit and one less Power than it has, so there is a change."""
    sample = XlsxRepository(FIXTURE).load()
    armor = next(p for p in sample.profiles if p.name == ARMOR_OF).equipped
    sword = Piece(name=SWORD_PIECE, slot="Sword", lines=SWORD_LINES, relayed=False, retuned_line=3)
    equipped = (*(name for name in armor if name != MO_BLADE_PIECE), SWORD_PIECE)
    pieces = {**sample.pieces, SWORD_PIECE: sword}
    guide = Counter(count_key(line, SWORD_PATH) for line in equipped_lines(equipped, pieces))
    guide.update({"Crit": 1, "Power": -1})
    profile = Profile(name=SWORD_PROFILE, guide=dict(guide), equipped=equipped, path=SWORD_PATH)
    return Inventory(pieces, (*sample.profiles[:PROFILE_SLOTS - 1], profile))


@pytest.fixture(scope="module")
def recalculated_with_a_sword(libreoffice, tmp_path_factory) -> Recalculated:
    return fill_and_recalculate(libreoffice, sword_and_spear_inventory(),
                                tmp_path_factory.mktemp("sword"), compared=PROFILE_SLOTS - 1)


RECALCULATED = {"8 profiles": "recalculated",
                f"{FEWER_PROFILES} profiles": "recalculated_with_fewer_profiles",
                "Sword + Spear": "recalculated_with_a_sword"}


SAMPLE_PARAM = pytest.param("8 profiles", marks=ON_THE_SAMPLE)
FEWER_PARAM = pytest.param(f"{FEWER_PROFILES} profiles", marks=ON_FEWER_PROFILES)
SWORD_PARAM = pytest.param("Sword + Spear", marks=ON_THE_SWORD_BUILD)


@pytest.fixture(params=[SAMPLE_PARAM, FEWER_PARAM, SWORD_PARAM])
def any_recalculated(request) -> Recalculated:
    return request.getfixturevalue(RECALCULATED[request.param])


@pytest.fixture(params=[SAMPLE_PARAM, SWORD_PARAM])
def full_recalculated(request) -> Recalculated:
    """The sheets that use every profile slot."""
    return request.getfixturevalue(RECALCULATED[request.param])


def test_no_formula_gives_an_error_after_the_recalculation(any_recalculated):
    _, values, filled, _ = any_recalculated
    formulas = list(every_formula(filled))
    assert formulas
    errors = [(tab, coordinate, values[tab][coordinate].value) for tab, coordinate, _ in formulas
              if str(values[tab][coordinate].value).startswith(ERROR_PREFIX)]
    assert errors == []


@ON_THE_SAMPLE
def test_the_optimizer_reads_the_recalculated_sheet_as_it_was_written(recalculated):
    """The flow SKILL.md follows: the profile names in the Guides and Inventory headers are
    formulas, so the reader depends on the recalculation. Profiles and equipped pieces are
    compared with make_fixture's own data, not with another reading of the sheet, so a reader bug
    cannot hide on both sides."""
    written, _, _, output = recalculated
    read = XlsxRepository(str(output)).load()
    assert [p.name for p in read.profiles] == ORDER
    for read_profile, written_profile in zip(read.profiles, written.profiles, strict=True):
        assert sorted(read_profile.equipped) == sorted(MARKS[read_profile.name]), read_profile.name
        assert dict(read_profile.guide) == dict(written_profile.guide), written_profile.name
        assert read_profile.path == PATHS[read_profile.name], read_profile.name
    assert {name: (p.slot, p.lines, p.relayed, p.retuned_line) for name, p in read.pieces.items()} == \
        {name: (p.slot, p.lines, p.relayed, p.retuned_line) for name, p in written.pieces.items()}


@ON_THE_SAMPLE
def test_the_optimizer_reads_an_exported_sheet_as_the_one_before_the_export(recalculated, tmp_path):
    """Another program renames History and adds a hidden tab (exported_sheet.py)."""
    _, _, _, output = recalculated
    exported = tmp_path / "exported.xlsx"
    export_file(output, exported, computed_values=True)
    assert "History_" in load_workbook(exported).sheetnames
    assert XlsxRepository(str(exported)).load() == XlsxRepository(str(output)).load()


def test_the_summary_counts_the_changes_extra_and_missing_the_optimizer_counts(full_recalculated):
    inventory, values, _, _ = full_recalculated
    summary = values["Summary"]
    for offset, profile in enumerate(inventory.profiles):
        row = SUMMARY_FIRST_ROW + offset
        lines = equipped_lines(profile.equipped, inventory.pieces)
        difference = diff(lines, profile.guide, profile.path)
        assert summary.cell(row, SUMMARY_CHANGES_COLUMN).value == changes(
            lines, profile.guide, profile.path), profile.name
        assert summary.cell(row, SUMMARY_CHECK_COLUMN).value == SUMMARY_CHECK_OK, profile.name
        assert parse_counts(summary.cell(row, SUMMARY_EXTRA_COLUMN).value, "Summary") == {
            line: count for line, count in difference.items() if count > 0}, profile.name
        assert parse_counts(summary.cell(row, SUMMARY_MISSING_COLUMN).value, "Summary") == {
            line: -count for line, count in difference.items() if count < 0}, profile.name


@ON_THE_SWORD_BUILD
def test_the_comparison_counts_formless_as_the_path_of_the_build(recalculated_with_a_sword):
    """Comparison counted each line by its own name, so Formless was in no row."""
    inventory, values, _, _ = recalculated_with_a_sword
    comparison, profile = values["Comparison"], inventory.profiles[-1]
    lines = Counter(count_key(line, profile.path)
                    for line in equipped_lines(profile.equipped, inventory.pieces))
    shown = {comparison.cell(row, 1).value: comparison.cell(row, 3).value
             for row in range(COMPARISON_FIRST_ROW, COMPARISON_FIRST_ROW + COMPARISON_LINES)}
    assert {line: count for line, count in shown.items() if count} == dict(lines)
    assert (shown["Max Bellstrike"], shown["Min Bellstrike"]) == (1, 1)
    assert comparison["B4"].value == 40 and not {"Max Formless", "Min Formless"} & set(shown)
    assert BASE_GUIDE_ROWS <= set(shown)


def test_the_check_asks_for_the_path_only_when_it_changes_the_count(libreoffice, tmp_path):
    """Without paths: Jade has no Formless line and its guide asks for no path line; Healer equips a
    Formless line; Tanque's guide also asks for one. The optimizer stops on the same builds."""
    sample = XlsxRepository(FIXTURE).load()
    inventory = Inventory(sample.pieces, tuple(replace(p, path=None) for p in sample.profiles))
    _, values, _, _ = fill_and_recalculate(libreoffice, inventory, tmp_path)
    checks = {p.name: values["Summary"].cell(SUMMARY_FIRST_ROW + offset, SUMMARY_CHECK_COLUMN).value
              for offset, p in enumerate(inventory.profiles)}
    assert {name for name, check in checks.items() if check == SUMMARY_CHECK_OK} == {"Jade PvE", "Jade PvP"}
    assert set(checks.values()) == {SUMMARY_CHECK_OK, CHECK_PATH}


@ON_FEWER_PROFILES
def test_an_unused_profile_slot_shows_blank_cells_not_zeros(recalculated_with_fewer_profiles):
    """Every cell that names a profile (Summary rows and line-by-line headers, the Builds block
    titles, the Guides and Inventory headers) and the Guides total of an unused slot is blank."""
    inventory, values, _, _ = recalculated_with_fewer_profiles
    unused = range(len(inventory.profiles), PROFILE_SLOTS)
    summary, guides, pieces, builds = (values[tab] for tab in ("Summary", "Guides", "Inventory", "Builds"))
    shown = [summary.cell(SUMMARY_FIRST_ROW + slot, column).value
             for slot in unused for column in range(1, SUMMARY_CHECK_COLUMN + 1)]
    shown += [summary.cell(SUMMARY_LINE_HEADER_ROW, SUMMARY_LINE_FIRST_COLUMN + slot).value for slot in unused]
    shown += [guides.cell(1, GUIDES_FIRST_PROFILE_COLUMN + slot).value for slot in unused]
    shown += [guides.cell(GUIDES_TOTAL_ROW, GUIDES_FIRST_PROFILE_COLUMN + slot).value for slot in unused]
    shown += [pieces.cell(1, INVENTORY_FIRST_PROFILE_COLUMN + slot).value for slot in unused]
    shown += [builds.cell(builds_block(values, slot)[1], column).value for slot in unused for column in (1, 2)]
    assert len(shown) > 0 and set(shown) <= {None, ""}


@ON_FEWER_PROFILES
def test_the_optimizer_reads_only_the_profiles_named(recalculated_with_fewer_profiles):
    _, _, _, output = recalculated_with_fewer_profiles
    assert [p.name for p in XlsxRepository(str(output)).load().profiles] == ORDER[:FEWER_PROFILES]


def builds_block(values: Workbook, offset: int) -> tuple[Worksheet, int]:
    """The Builds tab and the first row of the block of the profile at this position."""
    return values["Builds"], 1 + offset * BUILDS_BLOCK_ROWS


@ON_THE_SAMPLE
def test_each_build_lists_the_pieces_its_profile_equips(recalculated):
    inventory, values, _, _ = recalculated
    for offset, profile in enumerate(inventory.profiles):
        builds, top = builds_block(values, offset)
        first = top + BUILDS_FIRST_PIECE_ROW - 1
        shown = [builds.cell(row, 1).value for row in range(first, first + BUILDS_PIECE_ROWS)]
        assert builds.cell(top, 1).value == profile.name
        assert sorted(name for name in shown if name) == sorted(profile.equipped), profile.name


@ON_THE_SAMPLE
def test_a_pending_step_shows_only_in_the_builds_it_is_for(recalculated):
    inventory, values, _, _ = recalculated
    for offset, profile in enumerate(inventory.profiles):
        builds, top = builds_block(values, offset)
        step_row = top + BUILDS_FIRST_STEP_ROW - 1
        shown = [builds.cell(step_row, column).value for column in range(1, BUILDS_STEP_COLUMNS + 1)]
        if offset in PENDING_STEP_PROFILES:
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


RESIZED_SLOTS = 12


@ON_THE_SAMPLE
def test_a_resized_sheet_reads_and_counts_like_the_sheet_it_came_from(libreoffice, recalculated,
                                                                     tmp_path):
    """--resize rebuilds every formula: after a recalculation the bigger sheet gives no error,
    the optimizer reads the same inventory and the Summary counts the same changes."""
    soffice, uno_python = libreoffice
    _, _, _, original = recalculated
    resized, output = tmp_path / "resized.xlsx", tmp_path / "resized-recalculated.xlsx"
    # The recalculated sheet, as Claude has it: LibreOffice saved its boxes as =TRUE() formulas.
    resize_sheet(str(original), str(resized), RESIZED_SLOTS)
    subprocess.run([uno_python, str(RECALCULATE_SCRIPT), soffice, str(resized), str(output)],
                   check=True, timeout=RECALCULATE_SECONDS)
    values, formulas = load_workbook(output, data_only=True), load_workbook(resized)
    errors = [(tab, coordinate) for tab, coordinate, _ in every_formula(formulas)
              if str(values[tab][coordinate].value).startswith(ERROR_PREFIX)]
    assert errors == []
    before, after = XlsxRepository(str(original)), XlsxRepository(str(output))
    assert after.load() == before.load()
    assert dict(after.summary()) == dict(before.summary())


@ON_THE_SWORD_BUILD
def test_a_sword_and_spear_build_is_read_and_verified_end_to_end(recalculated_with_a_sword):
    """The case found in claude.ai (docs/history.md, generic weapons and godstats): a Sword build could not be
    loaded. Now it reads from the recalculated sheet, and the verification proposes its change."""
    written, _, _, output = recalculated_with_a_sword
    read = XlsxRepository(str(output)).load()
    profile = next(p for p in read.profiles if p.name == SWORD_PROFILE)
    assert read.pieces[SWORD_PIECE].slot == "Sword"
    assert sorted(profile.equipped) == sorted(written.profiles[-1].equipped)
    assert dict(profile.guide) == dict(written.profiles[-1].guide)
    report = ReportPresenter().render(BuildVerifier(MilpSolver()).verify(read))
    section = report.split(f"## {PROFILE_SLOTS}. {SWORD_PROFILE}: today 1 ")[1]
    assert "retune " in section.split("\n## ")[0]
