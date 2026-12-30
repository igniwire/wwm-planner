"""Steps for features/sheet_resize.feature: each scenario resizes a copy of the sample sheet
filled into the template. The resized sheet is compared by place, without a recalculation (the
LibreOffice test reads a recalculated one)."""
import shlex
import zipfile
from dataclasses import replace

import openpyxl
import pytest
from exported_sheet import export_changes
from fixture_paths import FIXTURE
from pytest_bdd import given, parsers, scenarios, then, when
from template_filling import fill_template

from wwm_planner.__main__ import main
from wwm_planner.adapters import XlsxRepository
from wwm_planner.adapters.sheet_version import version_label
from wwm_planner.adapters.xlsx_resize import (OLD_DROPDOWN_TAB, OLD_ROWS_BEFORE_GODSTATS,
                                              resize_sheet)
from wwm_planner.adapters.xlsx_template import (CATALOG_LINE_COLUMN, CATALOG_SLOT_COLUMN,
                                                GUIDES_FIRST_PROFILE_COLUMN,
                                                INVENTORY_FIRST_PROFILE_COLUMN,
                                                ORIGIN_ONLY_HEADER, SUMMARY_FIRST_PROFILE_ROW,
                                                TAB_ORDER, SheetLayout,
                                                build_workbook)
from wwm_planner.domain import DataError, Inventory
from wwm_planner.domain.catalog import DEFAULT_GODSTATS

scenarios("../features/sheet_resize.feature")

CATALOG_LISTS = {"Slot": CATALOG_SLOT_COLUMN, "Line": CATALOG_LINE_COLUMN}
FIRST_PIECE_ROW = 2
SUMMARY_HEADER_ROW, ON_HOLD_COLUMN, PATH_COLUMN = 3, 8, 9


@pytest.fixture
def sheet(tmp_path):
    path = tmp_path / "filled.xlsx"
    fill_template(XlsxRepository(FIXTURE).load(), path)
    return {"path": path, "output": tmp_path / "resized.xlsx", "workbook": None}


def edit(sheet, change):
    workbook = openpyxl.load_workbook(sheet["path"])
    change(workbook)
    workbook.save(sheet["path"])


# --- What the player wrote, by place ------------------------------------------------------

def profile_slots(workbook):
    header = [cell.value for cell in workbook["Guides"][1]]
    return header.index(ORIGIN_ONLY_HEADER) + 1 - GUIDES_FIRST_PROFILE_COLUMN


def player_data(path):
    """Profiles, guides by (profile, line), pieces with their boxes by profile, steps, history
    and the compared profile: what a resize must keep, whatever the slot count."""
    workbook = openpyxl.load_workbook(path)
    slots = profile_slots(workbook)
    summary, guides, inventory = workbook["Summary"], workbook["Guides"], workbook["Inventory"]
    names = [summary.cell(SUMMARY_FIRST_PROFILE_ROW + index, 1).value for index in range(slots)]
    profiles = [name for name in names if name]
    guide = {}
    for row in range(2, guides.max_row + 1):
        line = guides.cell(row, 1).value
        if line == "Total":
            break
        for index, name in enumerate(names):
            count = guides.cell(row, GUIDES_FIRST_PROFILE_COLUMN + index).value
            if name and count is not None:
                guide[(name, line)] = count
    pieces = {}
    for row in range(FIRST_PIECE_ROW, inventory.max_row + 1):
        piece = inventory.cell(row, 1).value
        if not piece:
            continue
        own = [inventory.cell(row, column).value
               for column in range(1, inventory.max_column + 1)
               if not INVENTORY_FIRST_PROFILE_COLUMN <= column < INVENTORY_FIRST_PROFILE_COLUMN + slots]
        boxes = {name for index, name in enumerate(names)
                 if inventory.cell(row, INVENTORY_FIRST_PROFILE_COLUMN + index).value is True}
        pieces[piece] = (tuple(own), frozenset(boxes))
    def rows(tab, skip=()):
        return [tuple(cell.value for cell in row if cell.column not in skip)
                for row in workbook[tab].iter_rows(min_row=2) if any(c.value for c in row)]
    on_hold = {name: summary.cell(SUMMARY_FIRST_PROFILE_ROW + index, ON_HOLD_COLUMN).value
               for index, name in enumerate(names) if name}
    paths = {name: summary.cell(SUMMARY_FIRST_PROFILE_ROW + index, PATH_COLUMN).value
             for index, name in enumerate(names) if name}
    return {"profiles": profiles, "on_hold": on_hold, "paths": paths, "guides": guide, "pieces": pieces,
            "steps": rows("Steps", skip={3}), "history": rows("History"),
            "compared": workbook["Comparison"]["B1"].value}


# --- Given --------------------------------------------------------------------------------

@given("the sample sheet filled into the template")
def filled(sheet):
    sheet["before"] = player_data(sheet["path"])


@given(parsers.parse("the sheet uses only its first {count:d} profiles"))
def fewer_profiles(sheet, count):
    sample = XlsxRepository(FIXTURE).load()
    fill_template(Inventory(sample.pieces, sample.profiles[:count]), sheet["path"])
    sheet["before"] = player_data(sheet["path"])


@given(parsers.parse('the sheet marks "{first}" and "{second}" on hold'))
def marks_on_hold(sheet, first, second):
    sample = XlsxRepository(FIXTURE).load()
    fill_template(Inventory(sample.pieces, tuple(replace(profile, on_hold=profile.name in (first, second))
                                                 for profile in sample.profiles)), sheet["path"])
    sheet["before"] = player_data(sheet["path"])


@given('the boxes are saved as the formulas "=TRUE()" and "=FALSE()"')
def boxes_as_formulas(sheet):
    def change(workbook):
        inventory = workbook["Inventory"]
        for row in inventory.iter_rows(min_row=FIRST_PIECE_ROW, min_col=INVENTORY_FIRST_PROFILE_COLUMN,
                                       max_col=INVENTORY_FIRST_PROFILE_COLUMN + profile_slots(workbook) - 1):
            for cell in row:
                cell.value = "=TRUE()" if cell.value is True else "=FALSE()"
    edit(sheet, change)


@given("the sheet has no On hold column")
def no_on_hold_column(sheet):
    def change(workbook):
        for row in range(SUMMARY_HEADER_ROW, SUMMARY_FIRST_PROFILE_ROW + 8):
            workbook["Summary"].cell(row, ON_HOLD_COLUMN).value = None
    edit(sheet, change)


@given("nothing changes")
def nothing_changes():
    pass


@given(parsers.re(r'the Catalog tab also lists the (?P<name_list>Slot|Line) "(?P<name>[^"]+)" '
                  r'as "(?P<kind>[^"]+)"$'))
def catalog_also_lists(sheet, name_list, name, kind):
    add_to_catalog(sheet, CATALOG_LISTS[name_list], [(name, kind)])


def add_to_catalog(sheet, column, entries):
    """In one edit: each one reads and writes the whole workbook."""
    def change(workbook):
        tab, row = workbook["Catalog"], 2
        while tab.cell(row, column).value:
            row += 1
        for row, (name, kind) in enumerate(entries, start=row):
            tab.cell(row, column).value, tab.cell(row, column + 1).value = name, kind
    edit(sheet, change)


@given(parsers.parse('the Catalog tab no longer lists the Line "{name}"'))
def catalog_drops(sheet, name):
    def change(workbook):
        tab, column = workbook["Catalog"], CATALOG_LINE_COLUMN
        row = next(row for row in range(2, tab.max_row + 1) if tab.cell(row, column).value == name)
        tab.delete_rows(row)
    edit(sheet, change)


@given(parsers.parse('the Inventory has a column "{header}" after its last one, with "{value}" '
                     'for the first piece'))
def extra_inventory_column(sheet, header, value):
    def change(workbook):
        tab = workbook["Inventory"]
        column = tab.max_column + 1
        tab.cell(1, column).value, tab.cell(FIRST_PIECE_ROW, column).value = header, value
    edit(sheet, change)


# The lists of the template made before the Catalog tab (2026-12-02).
FIRST_TEMPLATE_WEAPONS = ("Fan", "Umbrella", "Mo Blade", "Spear", "Drum")
FIRST_TEMPLATE_GODSTATS = ("All Martial", "All Mystic", "Single-Target Mystic", "Area Mystic",
                           "DMG vs Boss", "Vs. Player", "Fan %", "Umbrella %", "Mo Blade %",
                           "Art of Drum")


@given("the sheet has the hidden Dropdown options tab instead of the Catalog tab")
def old_sheet(sheet):
    """The sample filled into a sheet with the first template's lists, its Catalog tab
    replaced by the hidden tab the first template had."""
    blank = sheet["path"].with_name("first-template.xlsx")
    build_workbook(SheetLayout(weapons=FIRST_TEMPLATE_WEAPONS,
                               godstats=FIRST_TEMPLATE_GODSTATS)).save(blank)
    fill_template(XlsxRepository(FIXTURE).load(), sheet["path"], blank)
    def change(workbook):
        del workbook["Catalog"]
        options = workbook.create_sheet(OLD_DROPDOWN_TAB)
        for row, value in enumerate(FIRST_TEMPLATE_WEAPONS, start=1):
            options.cell(row, 1).value = value
        options.sheet_state = "hidden"
    edit(sheet, change)
    sheet["before"] = player_data(sheet["path"])


@given(parsers.re(r'the (?P<tab>How to use|Builds|Guides|Summary|Inventory) cell (?P<cell>[A-Z]+\d+) says '
                  r'"(?P<text>[^"]+)"$'))
def cell_says(sheet, tab, cell, text):
    edit(sheet, lambda workbook: workbook[tab].__setitem__(cell, text))


@given(parsers.parse("the sheet has no {tab} tab"))
def missing_tab(sheet, tab):
    edit(sheet, lambda workbook: workbook.remove(workbook[tab]))


@given(parsers.parse("the Catalog tab lists {count:d} more godstats"))
def many_godstats(sheet, count):
    add_to_catalog(sheet, CATALOG_LINE_COLUMN,
                   [(f"Godstat {number}", "Godstat") for number in range(count)])


@given(parsers.parse('the sheet has a tab "{tab}"'))
def extra_tab(sheet, tab):
    edit(sheet, lambda workbook: workbook.create_sheet(tab))


# --- When ---------------------------------------------------------------------------------

@when(parsers.parse("the sheet is resized to {slots:d} profile slots"))
def resized(sheet, slots):
    try:
        sheet["result"] = resize_sheet(str(sheet["path"]), str(sheet["output"]), slots)
    except DataError as error:
        sheet["error"] = str(error)


@when("the sheet is resized over itself")
def resized_over_itself(sheet):
    with pytest.raises(DataError) as error:
        resize_sheet(str(sheet["path"]), str(sheet["path"]))
    sheet["error"] = str(error.value)


@when(parsers.parse('the command line runs with "{arguments}"'))
def command_line(sheet, capsys, arguments):
    notes = sheet["path"].with_name("notes.txt")
    notes.write_text("not a sheet", encoding="utf-8")
    photos = sheet["path"].with_name("photos.xlsx")
    with zipfile.ZipFile(photos, "w") as archive:
        archive.writestr("photo.png", b"not a sheet")
    places = {"SHEET": str(sheet["path"]), "NEW": str(sheet["output"]),
              "MISSING.xlsx": "MISSING.xlsx", "notes.txt": str(notes),
              "photos.xlsx": str(photos)}
    words = [places.get(word, word) for word in shlex.split(arguments)]
    sheet["exit"] = main(words)
    captured = capsys.readouterr()
    sheet["printed"] = (captured.out + captured.err).replace(str(sheet["output"]), "NEW").replace(
        places["notes.txt"], "notes.txt").replace(places["photos.xlsx"], "photos.xlsx")


# --- Then ---------------------------------------------------------------------------------

def resized_workbook(sheet):
    return openpyxl.load_workbook(sheet["output"])


@then(parsers.parse("the resized sheet has {slots:d} profile slots"))
def has_slots(sheet, slots):
    assert profile_slots(resized_workbook(sheet)) == slots


@then("the resized sheet holds the same player data")
def same_data(sheet):
    assert player_data(sheet["output"]) == sheet["before"]


@then(parsers.parse('the Guides rows of the resized sheet have "{line}" just before "{next_line}"'))
def guide_row_order(sheet, line, next_line):
    guides = resized_workbook(sheet)["Guides"]
    names = [guides.cell(row, 1).value for row in range(2, guides.max_row + 1)]
    assert names.index(next_line) == names.index(line) + 1


def dropdown_values(sheet, catalog_column, inventory_column):
    workbook = resized_workbook(sheet)
    validation = next(rule for rule in workbook["Inventory"].data_validations.dataValidation
                      if f"{inventory_column}2" in rule.sqref)
    last_row = int(validation.formula1.rsplit("$", 1)[1])
    return [workbook["Catalog"].cell(row, catalog_column).value for row in range(2, last_row + 1)]


@then(parsers.parse('the line dropdown of the resized sheet offers "{line}"'))
def line_dropdown(sheet, line):
    assert line in dropdown_values(sheet, CATALOG_LINE_COLUMN, "E")


@then(parsers.parse('the slot dropdown of the resized sheet offers "{slot}"'))
def slot_dropdown(sheet, slot):
    assert slot in dropdown_values(sheet, CATALOG_SLOT_COLUMN, "B")


@then(parsers.parse('the resized Inventory has the column "{header}" after "{previous}", with '
                    '"{value}" for the first piece'))
def moved_column(sheet, header, previous, value):
    inventory = resized_workbook(sheet)["Inventory"]
    headers = [cell.value for cell in inventory[1]]
    column = headers.index(header) + 1
    assert headers[column - 2] == previous
    assert inventory.cell(FIRST_PIECE_ROW, column).value == value


@then(parsers.parse('the resized sheet has a Catalog tab with the weapons "{names}"'))
def catalog_weapons(sheet, names):
    catalog = resized_workbook(sheet)["Catalog"]
    weapons = [catalog.cell(row, CATALOG_SLOT_COLUMN).value for row in range(2, catalog.max_row + 1)
               if catalog.cell(row, CATALOG_SLOT_COLUMN + 1).value == "Weapon"]
    assert weapons == [name.strip() for name in names.split(",")]
    assert OLD_DROPDOWN_TAB not in resized_workbook(sheet).sheetnames
    assert sheet["result"].godstats == DEFAULT_GODSTATS


@then(parsers.parse('the resize lists "{place}" as template text replaced'))
def replaced(sheet, place):
    assert sheet["result"].replaced_texts == (() if place == "nothing" else (place,))


@then("the Summary cell A2 of the resized sheet has the current version")
def resized_has_the_current_version(sheet):
    assert openpyxl.load_workbook(sheet["output"])["Summary"]["A2"].value == version_label()


@then(parsers.parse('the resize says "{line}"'))
def says(sheet, line):
    assert line in sheet["result"].summary(str(sheet["output"])).splitlines()


@then(parsers.parse('the resize stops with a message that starts with "{start}"'))
def stops_with_start(sheet, start):
    assert sheet.get("error", "").startswith(start)


@then(parsers.parse('the resize stops with "{message}"'))
def stops_with(sheet, message):
    assert sheet.get("error") == message


@then("no resized sheet is written")
def nothing_written(sheet):
    assert not sheet["output"].exists()


@then(parsers.parse('it exits with {code:d} and prints a line that starts with "{start}"'))
def exits_with(sheet, code, start):
    assert sheet["exit"] == code
    assert any(line.startswith(start) for line in sheet["printed"].splitlines()), sheet["printed"]


@then(parsers.parse('the resized sheet has "{first}" and "{second}" on hold'))
def resized_keeps_on_hold(sheet, first, second):
    marks = player_data(sheet["output"])["on_hold"]
    assert {name for name, value in marks.items() if value == "Yes"} == {first, second}


@then("the resized sheet has the On hold column, with no build on hold")
def resized_has_the_column(sheet):
    summary = openpyxl.load_workbook(sheet["output"])["Summary"]
    assert summary.cell(SUMMARY_HEADER_ROW, ON_HOLD_COLUMN).value == "On hold"
    assert not any(player_data(sheet["output"])["on_hold"].values())


# --- Sheets made before the Path column ---------------------------------------------------

OLD_SHARED_ROW = "Max Formless / Max Stonesplit"


@given("the sheet was made before the Path column")
def before_the_path_column(sheet):
    """The sample filled into a sheet with the old Guides rows and no Path column."""
    blank = sheet["path"].with_name("before-path.xlsx")
    build_workbook(SheetLayout(rows_before_godstats=OLD_ROWS_BEFORE_GODSTATS)).save(blank)
    sample = XlsxRepository(FIXTURE).load()
    profiles = tuple(replace(profile, path=None, guide={
        OLD_SHARED_ROW if line == "Max Stonesplit" else line: count
        for line, count in profile.guide.items()}) for profile in sample.profiles)
    fill_template(Inventory(sample.pieces, profiles), sheet["path"], blank)
    edit(sheet, lambda workbook: workbook["Summary"].__setitem__("I3", None))


def summary_row(workbook, profile):
    summary = workbook["Summary"]
    return next(row for row in range(SUMMARY_FIRST_PROFILE_ROW, summary.max_row + 1)
                if summary.cell(row, 1).value == profile)


@given(parsers.parse('its Path of "{profile}" is written as "{path}"'))
def path_written(sheet, profile, path):
    def change(workbook):
        workbook["Summary"].cell(SUMMARY_HEADER_ROW, PATH_COLUMN).value = "Path"
        workbook["Summary"].cell(summary_row(workbook, profile), PATH_COLUMN).value = path
    edit(sheet, change)


def write_guide(sheet, profile, line, value):
    def change(workbook):
        guides = workbook["Guides"]
        row = next(row for row in range(2, guides.max_row + 1) if guides.cell(row, 1).value == line)
        column = (GUIDES_FIRST_PROFILE_COLUMN + summary_row(workbook, profile)
                  - SUMMARY_FIRST_PROFILE_ROW)
        guides.cell(row, column).value = value
    edit(sheet, change)


@given(parsers.parse('its old guide of "{profile}" also asks for {count:d} "{line}"'))
def old_guide_asks(sheet, profile, count, line):
    write_guide(sheet, profile, line, count)


@given(parsers.parse('its old guide of "{profile}" also has the text "{text}" in "{line}"'))
def old_guide_text(sheet, profile, text, line):
    write_guide(sheet, profile, line, text)


@then(parsers.parse('the resized guide of "{profile}" asks for {count:d} "{line}"'))
def resized_guide_asks(sheet, profile, count, line):
    assert "error" not in sheet, sheet["error"]
    assert player_data(sheet["output"])["guides"][(profile, line)] == count


@then(parsers.parse('the resized sheet has the paths "{paths}"'))
def resized_paths(sheet, paths):
    written = {name: path for name, path in player_data(sheet["output"])["paths"].items() if path}
    assert written == dict(entry.split(": ") for entry in paths.split(", "))


# --- Sheets that come back from another spreadsheet program -------------------------------

@given(parsers.parse('the sheet was exported by another program, which named its options tab "{tab}"'))
def exported(sheet, tab):
    edit(sheet, lambda workbook: export_changes(workbook, tab))


@given("the exported sheet was resized and exported again")
def resized_and_exported_again(sheet):
    again = sheet["path"].with_name("again.xlsx")
    resize_sheet(str(sheet["path"]), str(again))
    sheet["path"] = again
    exported(sheet, "Options")


@given(parsers.parse('the sheet has a {state} tab "{tab}" with "{first}" and "{second}"'))
def tab_with_values(sheet, state, tab, first, second):
    def change(workbook):
        added = workbook.create_sheet(tab)
        added.sheet_state = state
        added["A1"], added["A2"] = first, second
    edit(sheet, change)


@then("the resized sheet has the template's tabs")
def template_tabs(sheet):
    assert tuple(resized_workbook(sheet).sheetnames) == tuple(TAB_ORDER)
