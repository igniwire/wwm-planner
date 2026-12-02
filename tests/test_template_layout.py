"""Both blank templates show what the player writes and what is calculated: white input cells,
yellow cells to fill in first, grey calculated cells that refuse typing (a data validation that
works in Excel and Google Sheets), green input tabs, grey read-only tabs, a blue help tab."""
from pathlib import Path

import pytest
from fixture_paths import HERE
from openpyxl import load_workbook

TEMPLATES = Path(HERE).parent / "plantilla"
CALCULATED_FILL = "FFDDDDDD"
FIRST_TO_FILL = "FFF9DCA4"
GUARD_FORMULA = "FALSE"
INPUT_TAB, READ_TAB, HELP_TAB = "FF93C47D", "FFB7B7B7", "FF6FA8DC"

SPANISH = {
    "file": "wwm-hoja-de-builds.xlsx", "guard_title": "Celda calculada",
    "tabs": {"Resumen": READ_TAB, "Builds": READ_TAB, "Inventario": INPUT_TAB, "Pasos": INPUT_TAB,
             "Historial": INPUT_TAB, "Comparación": READ_TAB, "Guías": INPUT_TAB,
             "Cómo usar": HELP_TAB},
    "inputs": {"Inventario": "A2:U303", "Guías": "B2:I31", "Historial": "A2:I200",
               "Pasos": ("A2:B129", "D2:J129")},
    "first_to_fill": {"Resumen": "A4:A11", "Comparación": "B1"},
    "whole_tab_calculated": {"Builds": "A1:J143"},
    "hidden": "Dropdown options",
}
ENGLISH = {
    **SPANISH, "file": "wwm-builds-sheet.xlsx", "guard_title": "Calculated cell",
    "tabs": {"Summary": READ_TAB, "Builds": READ_TAB, "Inventory": INPUT_TAB, "Steps": INPUT_TAB,
             "History": INPUT_TAB, "Comparison": READ_TAB, "Guides": INPUT_TAB,
             "How to use": HELP_TAB},
    "inputs": {"Inventory": "A2:U303", "Guides": "B2:I31", "History": "A2:I200",
               "Steps": ("A2:B129", "D2:J129")},
    "first_to_fill": {"Summary": "A4:A11", "Comparison": "B1"},
}
LAYOUTS = [pytest.param(SPANISH, id="spanish"), pytest.param(ENGLISH, id="english")]


@pytest.fixture(scope="module", params=LAYOUTS)
def template(request):
    return request.param, load_workbook(TEMPLATES / request.param["file"])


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


def test_every_formula_is_grey_and_refuses_typing(template):
    layout, workbook = template
    for sheet in workbook.worksheets:
        for cell in (c for row in sheet.iter_rows() for c in row if is_formula(c)):
            assert cell.fill.fgColor.rgb == CALCULATED_FILL, f"{sheet.title}!{cell.coordinate}"
            assert guarded(sheet, cell.coordinate), f"{sheet.title}!{cell.coordinate}"


def test_a_whole_calculated_tab_is_grey_and_refuses_typing(template):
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


def test_cells_to_fill_first_are_yellow_and_accept_typing(template):
    layout, workbook = template
    for tab, area in layout["first_to_fill"].items():
        for cell in cells(workbook[tab], area):
            assert cell.fill.fgColor.rgb == FIRST_TO_FILL, f"{tab}!{cell.coordinate}"
            assert not guarded(workbook[tab], cell.coordinate), f"{tab}!{cell.coordinate}"


def test_tabs_are_colored_by_what_the_player_does_there(template):
    layout, workbook = template
    colors = {sheet.title: sheet.sheet_properties.tabColor.rgb
              for sheet in workbook.worksheets if sheet.sheet_state == "visible"}
    assert colors == layout["tabs"]
    assert workbook[layout["hidden"]].sheet_state == "hidden"
