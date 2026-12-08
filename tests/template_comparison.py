"""Compares two workbooks the way the player sees them: tabs, cells (values, formulas, array
ranges), look, column widths, frozen panes and data validations."""
from __future__ import annotations

from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.worksheet.worksheet import Worksheet


def cell_content(value):
    if isinstance(value, ArrayFormula):
        return ("array", value.ref, value.text)
    return value


def cell_look(cell):
    if not cell.has_style:
        return None
    return (cell.font.name, cell.font.sz, bool(cell.font.b),
            cell.fill.fgColor.rgb if cell.fill.fill_type else None,
            cell.alignment.vertical, bool(cell.alignment.wrap_text), cell.number_format)


def validations(sheet: Worksheet):
    found = set()
    for validation in sheet.data_validations.dataValidation:
        cells = frozenset(cell for area in validation.sqref.ranges for row in area.cells
                          for cell in [row])
        found.add((validation.type, validation.formula1, bool(validation.allow_blank),
                   bool(validation.showErrorMessage), validation.errorTitle, validation.error,
                   cells))
    return found


def sheet_differences(expected: Worksheet, actual: Worksheet) -> list[str]:
    differences = []
    rows = max(expected.max_row, actual.max_row)
    columns = max(expected.max_column, actual.max_column)
    for row in range(1, rows + 1):
        for column in range(1, columns + 1):
            want, got = expected.cell(row, column), actual.cell(row, column)
            if cell_content(want.value) != cell_content(got.value):
                differences.append(f"{expected.title}!{want.coordinate}: value "
                                   f"{cell_content(want.value)!r} != {cell_content(got.value)!r}")
            if cell_look(want) != cell_look(got):
                differences.append(f"{expected.title}!{want.coordinate}: look {cell_look(want)} != "
                                   f"{cell_look(got)}")
    widths = [{letter: dimension.width for letter, dimension in sheet.column_dimensions.items()
               if dimension.width} for sheet in (expected, actual)]
    checks = {
        "widths": widths,
        "frozen panes": [sheet.freeze_panes for sheet in (expected, actual)],
        "state": [sheet.sheet_state for sheet in (expected, actual)],
        "tab color": [sheet.sheet_properties.tabColor.rgb if sheet.sheet_properties.tabColor
                      else None for sheet in (expected, actual)],
        "validations": [validations(sheet) for sheet in (expected, actual)],
    }
    for name, (want, got) in checks.items():
        if want != got:
            differences.append(f"{expected.title}: {name} {want} != {got}")
    return differences


def workbook_differences(expected, actual) -> list[str]:
    if expected.sheetnames != actual.sheetnames:
        return [f"tabs {expected.sheetnames} != {actual.sheetnames}"]
    return [difference for name in expected.sheetnames
            for difference in sheet_differences(expected[name], actual[name])]
