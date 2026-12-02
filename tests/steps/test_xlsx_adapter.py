"""Steps for features/xlsx_adapter.feature: each scenario edits a copy of the sample sheet."""
import os
import subprocess
import sys

import openpyxl
from fixture_paths import FIXTURE, HERE
from pytest_bdd import given, parsers, scenarios, then, when

from wwm_planner.adapters import XlsxRepository
from wwm_planner.domain import DataError
from wwm_planner.domain.lines import LINES_PER_BUILD

scenarios("../features/xlsx_adapter.feature")

TEMPLATE = os.path.join(HERE, os.pardir, "plantilla", "wwm-hoja-de-builds.xlsx")
# A Windows console code page that cannot encode "→".
NOT_UTF8_CONSOLE = "cp850"
STREAMS = {"output": "stdout", "errors": "stderr"}
EXCLUDED_HEADER = "Excluidas en R"


def save(sheet, tmp_path):
    path = os.path.join(tmp_path, "sheet.xlsx")
    sheet["workbook"].save(path)
    sheet["path"] = path


def header_column(tab, header, row=1):
    return next(cell.column for cell in tab[row] if cell.value == header)


def row_named(tab, name, first_row=2):
    return next(row for row in range(first_row, tab.max_row + 1) if tab.cell(row, 1).value == name)


def set_piece_cell(sheet, tmp_path, name, header, value):
    tab = sheet["workbook"]["Inventario"]
    tab.cell(row_named(tab, name), header_column(tab, header)).value = value
    save(sheet, tmp_path)


# --- Given --------------------------------------------------------------------------------

@given("the sample sheet", target_fixture="sheet")
def the_sample_sheet():
    return {"workbook": openpyxl.load_workbook(FIXTURE), "path": FIXTURE, "arguments": None}


@given("the blank template")
def the_blank_template(sheet):
    sheet["path"] = TEMPLATE


@given(parsers.parse('the Resumen cell A{row:d} says "{text}"'))
def resumen_cell_says(sheet, tmp_path, row, text):
    sheet["workbook"]["Resumen"].cell(row, 1).value = text
    save(sheet, tmp_path)


@given(parsers.parse('the Resumen "{header}" of "{profile}" says "{text}"'))
def resumen_counts_say(sheet, tmp_path, header, profile, text):
    tab = sheet["workbook"]["Resumen"]
    header_row = row_named(tab, "Perfil", first_row=1)
    tab.cell(row_named(tab, profile, header_row), header_column(tab, header, header_row)).value = text
    save(sheet, tmp_path)


@given("the sheet has no Guías tab")
def no_guides_tab(sheet, tmp_path):
    del sheet["workbook"]["Guías"]
    save(sheet, tmp_path)


@given(parsers.parse('the Inventario header "{header}" says "{text}"'))
def inventory_header_says(sheet, tmp_path, header, text):
    tab = sheet["workbook"]["Inventario"]
    tab.cell(1, header_column(tab, header)).value = text
    save(sheet, tmp_path)


@given(parsers.parse("the Inventario row {row:d} has the piece of row {other:d}"))
def duplicate_piece(sheet, tmp_path, row, other):
    tab = sheet["workbook"]["Inventario"]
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


@given(parsers.parse('the "Excluidas en R" of "{piece}" is a column the sheet lacks'))
def no_excluded_column(sheet, tmp_path, piece):
    tab = sheet["workbook"]["Inventario"]
    tab.delete_cols(header_column(tab, EXCLUDED_HEADER))
    save(sheet, tmp_path)


@given(parsers.parse('the "Excluidas en R" of "{piece}" is empty'))
def excluded_is_empty(sheet, tmp_path, piece):
    set_piece_cell(sheet, tmp_path, piece, EXCLUDED_HEADER, None)


@given(parsers.parse('the "Excluidas en R" of "{piece}" says "{text}"'))
def excluded_says(sheet, tmp_path, piece, text):
    set_piece_cell(sheet, tmp_path, piece, EXCLUDED_HEADER, text)


@given(parsers.parse('the Relay of "{piece}" says "{text}"'))
def relay_says(sheet, tmp_path, piece, text):
    set_piece_cell(sheet, tmp_path, piece, "Relay", text)


@given(parsers.parse('the Slot of "{piece}" says "{text}"'))
def slot_says(sheet, tmp_path, piece, text):
    set_piece_cell(sheet, tmp_path, piece, "Slot", text)


@given("no file argument")
def no_file_argument(sheet):
    sheet["arguments"] = []


# --- When ---------------------------------------------------------------------------------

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

def inventory(read):
    assert read["error"] is None, read["error"]
    return read["inventory"]


@then(parsers.parse('the piece "{piece}" is in the slot {slot}'))
def piece_is_in_slot(read, piece, slot):
    assert inventory(read).pieces[piece].slot == slot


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
    assert all(sum(p.guide.values()) == LINES_PER_BUILD for p in inventory(read).profiles)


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
