"""Changes a sheet the way a spreadsheet program did when a player exported theirs (2026-12-30; no
file properties, so probably Google Sheets): History comes back as History_, and every dropdown
reads its options from a hidden tab, named in the player's language, instead of the Catalog tab."""
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter, range_boundaries
from openpyxl.workbook.workbook import Workbook

OPTIONS_TAB = "Opciones de lista desplegable"


def export_changes(workbook: Workbook, options_tab: str = OPTIONS_TAB) -> None:
    workbook["History"].title = "History_"
    options = workbook.create_sheet(options_tab)
    options.sheet_state = "hidden"
    column = 0
    for tab in workbook.worksheets:
        for rule in tab.data_validations.dataValidation:
            if rule.type != "list":
                continue
            values = _options_of(workbook, rule.formula1)
            column += 1
            for row, value in enumerate(values, start=1):
                options.cell(row, column).value = value
            letter = get_column_letter(column)
            rule.formula1 = f"'{options_tab}'!${letter}$1:${letter}${len(values)}"


def _options_of(workbook: Workbook, formula: str) -> list[object]:
    """The options of a dropdown: a list in quotes, or a range of another tab."""
    if formula.startswith('"'):
        return list(formula.strip('"').split(","))
    tab, cells = formula.lstrip("=").rsplit("!", 1)
    first_column, first_row, _, last_row = range_boundaries(cells)
    values = [workbook[tab.strip("'")].cell(row, first_column).value
              for row in range(first_row, last_row + 1)]
    return [value for value in values if value is not None]


def export_file(source: Path, destination: Path, computed_values: bool = False) -> None:
    """computed_values: keep what the formulas show instead of the formulas, for the reader."""
    workbook = load_workbook(source, data_only=computed_values)
    export_changes(workbook)
    workbook.save(destination)
