"""Steps for features/xlsx_adapter.feature: each scenario edits a copy of the sample sheet."""
import os
import subprocess
import sys
import zipfile

import openpyxl
from pytest_bdd import given, parsers, scenarios, then, when

from fixture_paths import FIXTURE, TEMPLATE
from template_filling import fill_template
from wwm_planner.adapters import XlsxRepository
from wwm_planner.adapters.sheet_layout import SheetLayout
from wwm_planner.adapters.sheet_schema import CATALOG_LINE_COLUMN, CATALOG_SLOT_COLUMN
from wwm_planner.adapters.sheet_version import version_label
from wwm_planner.adapters.xlsx_template import write_catalog
from wwm_planner.domain import DataError
from wwm_planner.domain.lines import LINES_PER_BUILD

scenarios("../features/xlsx_adapter.feature")

# A Windows console code page that cannot encode "→".
NOT_UTF8_CONSOLE = "cp850"
STREAMS = {"output": "stdout", "errors": "stderr"}
EXCLUDED_HEADER = "Excluded in R"
ON_HOLD_HEADER = "On hold"
BOX_STATES = {"ticked": True, "unticked": False, "empty": None}


WORD_CONTENT_TYPES = (
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-'
    'officedocument.wordprocessingml.document.main+xml"/></Types>')


def save(sheet, tmp_path):
    path = os.path.join(tmp_path, "sheet.xlsx")
    sheet["workbook"].save(path)
    sheet["path"] = path


def header_column(tab, header, row=1):
    return next(cell.column for cell in tab[row] if cell.value == header)


def row_named(tab, name, first_row=2):
    return next(row for row in range(first_row, tab.max_row + 1) if tab.cell(row, 1).value == name)


def set_piece_cell(sheet, tmp_path, name, header, value):
    tab = sheet["workbook"][sheet["inventory_tab"]]
    tab.cell(row_named(tab, name), header_column(tab, header)).value = value
    save(sheet, tmp_path)


# --- Given --------------------------------------------------------------------------------

@given("the sample sheet", target_fixture="sheet")
def the_sample_sheet():
    return {"workbook": openpyxl.load_workbook(FIXTURE), "path": FIXTURE, "arguments": None,
            "inventory_tab": "Inventory"}


@given(parsers.parse("the sheet has no {tab} tab"))
def no_tab(sheet, tmp_path, tab):
    del sheet["workbook"][tab]
    save(sheet, tmp_path)


@given("the blank template")
def the_blank_template(sheet):
    sheet["path"] = TEMPLATE


@given(parsers.parse('the {tab_name} cell A{row:d} says "{text}"'))
def summary_cell_says(sheet, tmp_path, tab_name, row, text):
    sheet["workbook"][tab_name].cell(row, 1).value = text
    save(sheet, tmp_path)


@given("the sheet has the current version in Summary A2")
def has_the_current_version(sheet, tmp_path):
    sheet["workbook"]["Summary"]["A2"] = version_label()
    save(sheet, tmp_path)


@given(parsers.parse("the Summary cell A{row:d} is empty"))
def summary_cell_is_empty(sheet, tmp_path, row):
    sheet["workbook"]["Summary"].cell(row, 1).value = None
    save(sheet, tmp_path)


@given(parsers.parse('the profile "{profile}" is removed from the Summary, the Guides and the '
                     'Inventory'))
def profile_removed(sheet, tmp_path, profile):
    remove_profile(sheet, profile)
    save(sheet, tmp_path)


@given(parsers.parse('the sheet has only the profile "{profile}"'))
def only_profile(sheet, tmp_path, profile):
    """One profile to verify: enough for what the command line prints before the report."""
    summary = sheet["workbook"]["Summary"]
    first_row = row_named(summary, "Profile", first_row=1) + 1
    names = [summary.cell(row, 1).value for row in range(first_row, summary.max_row + 1)]
    for name in names:
        if name != profile:
            remove_profile(sheet, name)
    save(sheet, tmp_path)


def remove_profile(sheet, profile):
    summary = sheet["workbook"]["Summary"]
    summary.cell(row_named(summary, profile), 1).value = None
    for tab_name in ("Guides", "Inventory"):
        tab = sheet["workbook"][tab_name]
        tab.delete_cols(header_column(tab, profile))


@given(parsers.parse('the Summary "{header}" of "{profile}" says "{text}"'))
def summary_counts_say(sheet, tmp_path, header, profile, text):
    tab = sheet["workbook"]["Summary"]
    header_row = row_named(tab, "Profile", first_row=1)
    tab.cell(row_named(tab, profile, header_row), header_column(tab, header, header_row)).value = text
    save(sheet, tmp_path)


def set_on_hold(sheet, tmp_path, profile, value):
    """The sample sheet was made before the column: add it after the last one, as a player would."""
    tab = sheet["workbook"]["Summary"]
    header_row = row_named(tab, "Profile", first_row=1)
    column = max(cell.column for cell in tab[header_row] if cell.value) + 1
    tab.cell(header_row, column).value = ON_HOLD_HEADER
    tab.cell(row_named(tab, profile, header_row), column).value = value
    save(sheet, tmp_path)


@given(parsers.parse('the On hold of "{profile}" says "{text}"'))
def on_hold_says(sheet, tmp_path, profile, text):
    set_on_hold(sheet, tmp_path, profile, text)


@given(parsers.parse('the On hold of "{profile}" is empty'))
def on_hold_is_empty(sheet, tmp_path, profile):
    set_on_hold(sheet, tmp_path, profile, None)


@given(parsers.parse('the On hold of "{profile}" is a column the sheet lacks'))
def no_on_hold_column(sheet, profile):
    tab = sheet["workbook"]["Summary"]
    assert ON_HOLD_HEADER not in [cell.value for row in tab.iter_rows() for cell in row]


@given(parsers.parse('the {tab_name} header "{header}" says "{text}"'))
def inventory_header_says(sheet, tmp_path, tab_name, header, text):
    tab = sheet["workbook"][tab_name]
    tab.cell(1, header_column(tab, header)).value = text
    save(sheet, tmp_path)


@given(parsers.parse("the Inventory row {row:d} has the piece of row {other:d}"))
def duplicate_piece(sheet, tmp_path, row, other):
    tab = sheet["workbook"]["Inventory"]
    tab.cell(row, 1).value = tab.cell(other, 1).value
    save(sheet, tmp_path)


@given("a path where no file is")
def no_file(sheet, tmp_path):
    sheet["path"] = os.path.join(tmp_path, "missing.xlsx")


@given(parsers.parse("a text file named {name}"))
def a_text_file(sheet, tmp_path, name):
    sheet["path"] = os.path.join(tmp_path, name)
    with open(sheet["path"], "w", encoding="utf-8") as file:
        file.write("not a sheet")


@given("a zip of photos renamed to photos.xlsx")
def a_zip_of_photos(sheet, tmp_path):
    sheet["path"] = os.path.join(tmp_path, "photos.xlsx")
    with zipfile.ZipFile(sheet["path"], "w") as archive:
        archive.writestr("photo.png", b"not a sheet")


@given("a Word document renamed to notes.xlsx")
def a_word_document(sheet, tmp_path):
    """A valid Office file whose main part is not a workbook."""
    sheet["path"] = os.path.join(tmp_path, "notes.xlsx")
    with zipfile.ZipFile(sheet["path"], "w") as archive:
        archive.writestr("[Content_Types].xml", WORD_CONTENT_TYPES)


@given(parsers.parse('the "Excluded in R" of "{piece}" is a column the sheet lacks'))
def no_excluded_column(sheet, tmp_path, piece):
    tab = sheet["workbook"]["Inventory"]
    tab.delete_cols(header_column(tab, EXCLUDED_HEADER))
    save(sheet, tmp_path)


@given(parsers.parse('the "Excluded in R" of "{piece}" is empty'))
def excluded_is_empty(sheet, tmp_path, piece):
    set_piece_cell(sheet, tmp_path, piece, EXCLUDED_HEADER, None)


@given(parsers.parse('the "Excluded in R" of "{piece}" says "{text}"'))
def excluded_says(sheet, tmp_path, piece, text):
    set_piece_cell(sheet, tmp_path, piece, EXCLUDED_HEADER, text)


@given(parsers.parse('the Relay of "{piece}" is empty'))
def relay_is_empty(sheet, tmp_path, piece):
    set_piece_cell(sheet, tmp_path, piece, "Relay", None)


@given("the sheet is the old Spanish sheet, with a Resumen tab")
def old_spanish_sheet(sheet, tmp_path):
    sheet["workbook"]["Summary"].title = "Resumen"
    save(sheet, tmp_path)


@given(parsers.parse('the {profile} box of "{piece}" is {state}'))
def profile_box_is(sheet, tmp_path, profile, piece, state):
    set_piece_cell(sheet, tmp_path, piece, profile, BOX_STATES[state])


@given(parsers.parse('the Relay of "{piece}" says "{text}"'))
def relay_says(sheet, tmp_path, piece, text):
    set_piece_cell(sheet, tmp_path, piece, "Relay", text)


@given(parsers.parse('the Line R of "{piece}" says "{text}"'))
def retuned_line_says(sheet, tmp_path, piece, text):
    set_piece_cell(sheet, tmp_path, piece, "Line R", text)


@given(parsers.parse('the Slot of "{piece}" says "{text}"'))
def slot_says(sheet, tmp_path, piece, text):
    set_piece_cell(sheet, tmp_path, piece, "Slot", text)


@given(parsers.parse('the Slot of "{piece}" is empty'))
def slot_is_empty(sheet, tmp_path, piece):
    set_piece_cell(sheet, tmp_path, piece, "Slot", None)


@given("the sample sheet filled into the template and saved without recalculating it")
def filled_not_recalculated(sheet, tmp_path):
    sheet["path"] = os.path.join(tmp_path, "filled.xlsx")
    fill_template(XlsxRepository(FIXTURE).load(), sheet["path"])


@given(parsers.parse('the {profile} box of "{piece}" says "{text}"'))
def profile_box_says(sheet, tmp_path, profile, piece, text):
    set_piece_cell(sheet, tmp_path, piece, profile, text)


@given(parsers.parse('the Guides column of "{profile}" is empty'))
def guide_column_is_empty(sheet, tmp_path, profile):
    tab = sheet["workbook"]["Guides"]
    column = header_column(tab, profile)
    for row in range(2, tab.max_row + 1):
        tab.cell(row, column).value = None
    save(sheet, tmp_path)


@given(parsers.parse('the guide of "{profile}" says {count:g} for "{line}"'))
def guide_count_says(sheet, tmp_path, profile, count, line):
    tab = sheet["workbook"]["Guides"]
    tab.cell(row_named(tab, line), header_column(tab, profile)).value = count
    save(sheet, tmp_path)


@given(parsers.parse('the Inventory has a column "{header}" with a ticked box for "{piece}"'))
def extra_profile_column(sheet, tmp_path, header, piece):
    tab = sheet["workbook"]["Inventory"]
    column = tab.max_column + 1
    tab.cell(1, column).value = header
    tab.cell(row_named(tab, piece), column).value = True
    save(sheet, tmp_path)


@given("no file argument")
def no_file_argument(sheet):
    sheet["arguments"] = []


# --- When ---------------------------------------------------------------------------------

# --- The Catalog tab ----------------------------------------------------------------------

CATALOG_LISTS = {"Slot": CATALOG_SLOT_COLUMN, "Line": CATALOG_LINE_COLUMN}


def catalog_tab(sheet):
    return sheet["workbook"]["Catalog"]


@given("the sheet has the template's Catalog tab")
def has_the_catalog_tab(sheet, tmp_path):
    write_catalog(sheet["workbook"].create_sheet("Catalog"), SheetLayout())
    save(sheet, tmp_path)


@given(parsers.re(r'the Catalog tab also lists the (?P<name_list>Slot|Line) "(?P<name>[^"]+)" '
                  r'as "(?P<kind>[^"]*)"$'))
def catalog_also_lists(sheet, tmp_path, name_list, name, kind):
    tab, column = catalog_tab(sheet), CATALOG_LISTS[name_list]
    row = 2
    while tab.cell(row, column).value:
        row += 1
    tab.cell(row, column).value = name
    tab.cell(row, column + 1).value = kind or None
    save(sheet, tmp_path)


@given(parsers.parse('the Catalog tab lists the {name_list} "{old}" as "{new}"'))
def catalog_renames(sheet, tmp_path, name_list, old, new):
    tab, column = catalog_tab(sheet), CATALOG_LISTS[name_list]
    row = next(row for row in range(2, tab.max_row + 1) if tab.cell(row, column).value == old)
    tab.cell(row, column).value = new
    save(sheet, tmp_path)


@given(parsers.parse('the Kind column after the Catalog {name_list} is headed "{text}"'))
def catalog_kind_header(sheet, tmp_path, name_list, text):
    catalog_tab(sheet).cell(1, CATALOG_LISTS[name_list] + 1).value = text
    save(sheet, tmp_path)


@given(parsers.parse('the Catalog {name_list} column is headed "{text}"'))
def catalog_name_header(sheet, tmp_path, name_list, text):
    catalog_tab(sheet).cell(1, CATALOG_LISTS[name_list]).value = text
    save(sheet, tmp_path)


@then(parsers.parse("the sheet's catalog has the weapons \"{names}\""))
def catalog_weapons(read, names):
    assert sorted(read["inventory"].catalog.weapons) == [name.strip() for name in names.split(",")]


@then(parsers.parse("the sheet's catalog has the godstat \"{name}\""))
def catalog_godstat(read, name):
    assert name in read["inventory"].catalog.godstats


@when("the sheet is read", target_fixture="read")
def the_sheet_is_read(sheet):
    repository = XlsxRepository(sheet["path"])
    try:
        return {"inventory": repository.load(), "summary": repository.summary(), "error": None}
    except DataError as error:
        return {"error": str(error)}


@when("the command line runs on a console that is not UTF-8", target_fixture="run")
def the_command_line_runs(sheet):
    arguments = [sheet["path"]] if sheet["arguments"] is None else sheet["arguments"]
    environment = {key: value for key, value in os.environ.items()
                   if key not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    return subprocess.run([sys.executable, "-m", "wwm_planner", *arguments], capture_output=True,
                          env={**environment, "PYTHONIOENCODING": NOT_UTF8_CONSOLE})


# --- Then ---------------------------------------------------------------------------------

def _output(run):
    return run.stdout.decode("utf-8")


@then(parsers.parse('its output starts with "{start}"'))
def output_starts_with(run, start):
    assert run.returncode == 0
    assert _output(run).startswith(start)


def inventory(read):
    assert read["error"] is None, read["error"]
    return read["inventory"]


@then(parsers.parse('the piece "{piece}" is in the slot {slot}'))
def piece_is_in_slot(read, piece, slot):
    assert inventory(read).pieces[piece].slot == slot


@then(parsers.re(r'(?P<profile>.+) (?P<equips>equips|does not equip) "(?P<piece>[^"]+)"$'))
def profile_equips(read, profile, equips, piece):
    equipped = next(p for p in inventory(read).profiles if p.name == profile).equipped
    assert (piece in equipped) == (equips == "equips")


@then(parsers.parse('the profiles are "{names}"'))
def profiles_are(read, names):
    assert [p.name for p in inventory(read).profiles] == [n.strip() for n in names.split(",")]


@then(parsers.parse('the first profile is "{name}"'))
def first_profile_is(read, name):
    assert inventory(read).profiles[0].name == name


@then(parsers.parse('the reading stops with "{message}"'))
def reading_stops_with(read, message):
    assert read["error"] == message


@then(parsers.parse('the reading stops with a message that starts with "{start}"'))
def reading_stops_with_start(read, start):
    assert read["error"] is not None and read["error"].startswith(start)


@then(parsers.parse('the guide of "{name}" has {count:d} "{row}" and no "{absent}"'))
def guide_has(read, name, count, row, absent):
    guide = next(p.guide for p in inventory(read).profiles if p.name == name)
    assert guide[row] == count and absent not in guide




@then("every guide adds up to 40 lines")
def every_guide_adds_up(read):
    profiles = inventory(read).profiles
    assert profiles
    assert all(sum(p.guide.values()) == LINES_PER_BUILD for p in profiles)


@then(parsers.parse('the builds on hold are "{builds}"'))
def builds_on_hold(read, builds):
    on_hold = [profile.name for profile in inventory(read).profiles if profile.on_hold]
    assert on_hold == ([] if builds == "none" else builds.split(", "))


@then(parsers.parse('"{piece}" has "{recorded}" recorded as retuned out and its history is '
                    '{history}'))
def recorded_outcomes(read, piece, recorded, history):
    read_piece = inventory(read).pieces[piece]
    expected = set() if recorded == "none" else {o.strip() for o in recorded.split(",")}
    assert set(read_piece.excluded_outcomes) == expected
    assert read_piece.retune_history_known == (history == "known")


@then(parsers.re(r'"(?P<piece>[^"]+)" is (?P<frozen>relayed|not relayed)$'))
def piece_is_frozen(read, piece, frozen):
    assert inventory(read).pieces[piece].relayed == (frozen == "relayed")


@then(parsers.parse('it exits with {code:d} and its {stream} has the line "{line}"'))
def exits_with(run, code, stream, line):
    text = getattr(run, STREAMS[stream]).decode("utf-8")
    assert run.returncode == code
    assert line in [entry.strip() for entry in text.splitlines()], text
    assert "Traceback" not in run.stderr.decode("utf-8")


# --- The Path column ------------------------------------------------------------------------

def set_path_cell(sheet, tmp_path, profile, value):
    tab = sheet["workbook"]["Summary"]
    header_row = row_named(tab, "Profile", first_row=1)
    tab.cell(row_named(tab, profile, header_row), header_column(tab, "Path", header_row)).value = value
    save(sheet, tmp_path)


@given(parsers.parse('the Path of "{profile}" says "{text}"'))
def path_says(sheet, tmp_path, profile, text):
    set_path_cell(sheet, tmp_path, profile, text)


@given(parsers.parse('the Path of "{profile}" is empty'))
def path_is_empty(sheet, tmp_path, profile):
    set_path_cell(sheet, tmp_path, profile, None)


@given(parsers.parse('the Path of "{profile}" is a column the sheet lacks'))
def no_path_column(sheet, tmp_path, profile):
    tab = sheet["workbook"]["Summary"]
    tab.delete_cols(header_column(tab, "Path", row_named(tab, "Profile", first_row=1)))
    save(sheet, tmp_path)


@given(parsers.parse('the Guides row "{line}" is named "{old_name}"'))
def guides_row_is_named(sheet, tmp_path, line, old_name):
    tab = sheet["workbook"]["Guides"]
    tab.cell(row_named(tab, line), 1).value = old_name
    save(sheet, tmp_path)


@then(parsers.parse('the path of "{name}" is {path}'))
def path_of_the_profile(read, name, path):
    profile = next(p for p in inventory(read).profiles if p.name == name)
    assert profile.path == (None if path == "not said" else path)
