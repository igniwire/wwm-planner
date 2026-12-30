"""The blank template shows what the player writes and what is calculated, in igniwire's palette:
white input cells, lime cells to fill in first, light grey calculated or fixed cells that refuse
typing (a data validation that works in Excel and Google Sheets), gunmetal input tabs, grey
read-only tabs, a lime help tab; each fill with its own text colour.
Every check also runs on the template after Claude fills it with openpyxl, the way it does in
claude.ai: the save must keep the guard and the colors."""
from pathlib import Path

import pytest
from fixture_paths import FIXTURE, TEMPLATE
from openpyxl import load_workbook
from template_filling import fill_template

from wwm_planner.adapters import XlsxRepository

CALCULATED_FILL = "FFDDE1E5"
FIRST_TO_FILL = "FFC6FF00"
HEADER_FILL = "FF23262B"
GUARD_FORMULA = "FALSE"
INPUT_TAB, READ_TAB, HELP_TAB = "FF23262B", "FF959CA6", "FFC6FF00"
# The text on each fill, for contrast.
TEXT_ON = {CALCULATED_FILL: "FF555C66", FIRST_TO_FILL: "FF16181C", HEADER_FILL: "FFEEF1F4"}

LAYOUT = {
    "guard_title": "Calculated cell",
    "tabs": {"Summary": READ_TAB, "Builds": READ_TAB, "Inventory": INPUT_TAB, "Steps": INPUT_TAB,
             "History": INPUT_TAB, "Comparison": READ_TAB, "Guides": INPUT_TAB,
             "Catalog": INPUT_TAB, "How to use": HELP_TAB},
    "inputs": {"Summary": "H4:I11", "Inventory": "A2:U303", "Guides": "B2:I31", "History": "A2:I200",
               "Steps": ("A2:B129", "D2:J129"),
               # Below the game's own rows: where the player adds weapons and godstats.
               "Catalog": ("A8:B100", "D23:E100")},
    # The game's own values: armor slots, base lines, Relay and Status.
    "fixed": {"Catalog": ("A2:B7", "D2:E22", "G2:G4", "H2:H4")},
    "first_to_fill": {"Summary": "A4:A11", "Comparison": "B1"},
    "whole_tab_calculated": {"Builds": "A1:J143"},
}


@pytest.fixture(scope="module", params=["blank", "filled by Claude"])
def template(request, tmp_path_factory):
    path = TEMPLATE
    if request.param == "filled by Claude":
        path = tmp_path_factory.mktemp("filled") / Path(TEMPLATE).name
        fill_template(XlsxRepository(FIXTURE).load(), path)
    return LAYOUT, load_workbook(path)


def is_formula(cell):
    return (isinstance(cell.value, str) and cell.value.startswith("=")) or \
        type(cell.value).__name__ == "ArrayFormula"


def guards(sheet):
    return [rule for rule in sheet.data_validations.dataValidation if rule.formula1 == GUARD_FORMULA]


def guarded(sheet, coordinate):
    return any(coordinate in rule.sqref for rule in guards(sheet))


def cells(sheet, areas):
    """Every cell of one area ("A2:U303", or a single cell) or of several."""
    for area in (areas,) if isinstance(areas, str) else areas:
        if ":" not in area:
            yield sheet[area]
            continue
        yield from (cell for row in sheet[area] for cell in row)


def test_every_formula_is_light_grey_and_refuses_typing(template):
    layout, workbook = template
    for sheet in workbook.worksheets:
        for cell in (c for row in sheet.iter_rows() for c in row if is_formula(c)):
            assert cell.fill.fgColor.rgb == CALCULATED_FILL, f"{sheet.title}!{cell.coordinate}"
            assert guarded(sheet, cell.coordinate), f"{sheet.title}!{cell.coordinate}"


def test_a_whole_calculated_tab_is_light_grey_and_refuses_typing(template):
    layout, workbook = template
    tab, area = next(iter(layout["whole_tab_calculated"].items()))
    for cell in cells(workbook[tab], area):
        assert cell.fill.fgColor.rgb == CALCULATED_FILL and guarded(workbook[tab], cell.coordinate)


def test_the_warning_says_the_cell_is_calculated(template):
    layout, workbook = template
    for sheet in workbook.worksheets:
        for rule in guards(sheet):
            assert rule.showErrorMessage and rule.errorTitle == layout["guard_title"] and rule.error


def test_input_cells_are_white_and_accept_typing(template):
    layout, workbook = template
    for tab, areas in layout["inputs"].items():
        for cell in cells(workbook[tab], areas):
            assert cell.fill.fill_type is None, f"{tab}!{cell.coordinate}"
            assert not guarded(workbook[tab], cell.coordinate), f"{tab}!{cell.coordinate}"


def test_cells_to_fill_first_are_lime_and_accept_typing(template):
    layout, workbook = template
    for tab, area in layout["first_to_fill"].items():
        for cell in cells(workbook[tab], area):
            assert cell.fill.fgColor.rgb == FIRST_TO_FILL, f"{tab}!{cell.coordinate}"
            assert not guarded(workbook[tab], cell.coordinate), f"{tab}!{cell.coordinate}"


def test_every_coloured_cell_has_the_text_colour_of_its_fill(template):
    """Dark gunmetal headers need light text; the default black would be unreadable."""
    _, workbook = template
    coloured = [(sheet.title, cell) for sheet in workbook.worksheets
                for row in sheet.iter_rows() for cell in row
                if cell.fill.fill_type and cell.fill.fgColor.rgb in TEXT_ON]
    wrong = [f"{tab}!{cell.coordinate}" for tab, cell in coloured
             if cell.font.color is None or cell.font.color.rgb != TEXT_ON[cell.fill.fgColor.rgb]]
    assert coloured and wrong == []
    assert any(cell.fill.fgColor.rgb == HEADER_FILL for row in workbook["Summary"].iter_rows()
               for cell in row)


def test_tabs_are_colored_by_what_the_player_does_there(template):
    layout, workbook = template
    colors = {sheet.title: sheet.sheet_properties.tabColor.rgb
              for sheet in workbook.worksheets if sheet.sheet_state == "visible"}
    assert colors == layout["tabs"]
    assert [sheet.title for sheet in workbook.worksheets if sheet.sheet_state != "visible"] == []


def test_the_games_own_catalog_values_are_light_grey_and_refuse_typing(template):
    layout, workbook = template
    for tab, areas in layout["fixed"].items():
        for cell in cells(workbook[tab], areas):
            assert cell.value is not None, f"{tab}!{cell.coordinate}"
            assert cell.fill.fgColor.rgb == CALCULATED_FILL, f"{tab}!{cell.coordinate}"
            assert guarded(workbook[tab], cell.coordinate), f"{tab}!{cell.coordinate}"


def test_on_hold_and_path_offer_their_values_for_every_profile_slot(template):
    _, workbook = template
    offered = {str(area): validation.formula1
               for validation in workbook["Summary"].data_validations.dataValidation
               if validation.type == "list" for area in validation.sqref.ranges}
    assert offered == {"H4:H11": '"Yes,No"',
                       "I4:I11": '"Bellstrike,Silkbind,Bamboocut,Stonesplit"'}
