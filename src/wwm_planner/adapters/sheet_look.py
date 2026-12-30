"""How the sheet looks, and the writer that gives each cell its look and its guard."""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import cache

from openpyxl.cell import Cell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.worksheet.worksheet import Worksheet

from wwm_planner.adapters import sheet_texts as texts
from wwm_planner.adapters.sheet_formulas import checked
from wwm_planner.adapters.sheet_schema import (
    BUILDS_TAB,
    CATALOG_TAB,
    COMPARISON_TAB,
    GUIDES_TAB,
    HELP_TAB,
    HISTORY_TAB,
    INVENTORY_TAB,
    STEPS_TAB,
    SUMMARY_TAB,
)

# igniwire's palette, each colour with one meaning: light grey (ice) calculated, gunmetal header,
# lime (acid) what to fill in first; white (no fill) what the player writes. The text on each
# fill is chosen for contrast: 5.1:1, 13.4:1 and 15:1.
CALCULATED_FILL, HEADER_FILL, FIRST_TO_FILL_FILL = "FFDDE1E5", "FF23262B", "FFC6FF00"
TEXT_ON_FILL = {CALCULATED_FILL: "FF555C66", HEADER_FILL: "FFEEF1F4", FIRST_TO_FILL_FILL: "FF16181C"}
# Tabs: gunmetal where the player writes, grey where they only read, lime for the help (start here).
INPUT_TAB_COLOR, READ_TAB_COLOR, HELP_TAB_COLOR = "FF23262B", "FF959CA6", "FFC6FF00"
DATE_FORMAT = "yyyy-mm-dd"
FONT_NAME, FONT_SIZE = "Arial", 10
TAB_COLORS = {SUMMARY_TAB: READ_TAB_COLOR, BUILDS_TAB: READ_TAB_COLOR,
              INVENTORY_TAB: INPUT_TAB_COLOR, STEPS_TAB: INPUT_TAB_COLOR,
              HISTORY_TAB: INPUT_TAB_COLOR, COMPARISON_TAB: READ_TAB_COLOR,
              GUIDES_TAB: INPUT_TAB_COLOR, CATALOG_TAB: INPUT_TAB_COLOR,
              HELP_TAB: HELP_TAB_COLOR}
# Column widths in characters (Excel's unit), by tab.
COLUMN_WIDTHS: dict[str, dict[str, float]] = {
    SUMMARY_TAB: {"A": 32.85714285714285},
    STEPS_TAB: {"A": 24.28571428571428, "B": 14.28571428571429, "C": 15.71428571428571,
                "D": 31.42857142857143, "E": 30.0, "G": 54.28571428571428, "H": 40.0,
                "I": 14.28571428571429, "J": 7.142857142857143},
    HISTORY_TAB: {"A": 24.28571428571428, "B": 14.28571428571429, "C": 31.42857142857143,
                  "D": 30.0, "F": 54.28571428571428, "G": 40.0, "H": 14.28571428571429,
                  "I": 7.142857142857143},
    GUIDES_TAB: {"A": 31.42857142857143},
    CATALOG_TAB: {"A": 16.0, "B": 10.0, "C": 3.0, "D": 31.42857142857143, "E": 10.0, "F": 3.0,
                  "G": 10.0, "H": 10.0},
    HELP_TAB: {"A": 20.0, "B": 100.0},
}


@dataclass(frozen=True)
class Style:
    bold: bool = False
    fill: str | None = None
    wrap: bool = False
    number_format: str = "General"


PLAIN = Style()
HEADER = Style(bold=True, fill=HEADER_FILL)
CALCULATED = Style(fill=CALCULATED_FILL)
CALCULATED_HEADER = Style(bold=True, fill=CALCULATED_FILL)
FIRST_TO_FILL = Style(fill=FIRST_TO_FILL_FILL)
TITLE = Style(bold=True)
WRAPPED = Style(wrap=True)
DATE = Style(number_format=DATE_FORMAT)


class TabWriter:
    """Writes cells with their look and remembers which ones are calculated."""

    def __init__(self, sheet: Worksheet) -> None:
        self.sheet = sheet
        self.calculated: list[str] = []

    def write(self, row: int, column_number: int, value: object, style: Style,
              array: bool = False) -> None:
        cell = self.sheet.cell(row, column_number)
        if isinstance(value, str) and value.startswith("="):
            value = checked(value)
            if array:
                value = ArrayFormula(cell.coordinate, value)
        cell.value = value
        apply_style(cell, style)

    def calc(self, row: int, column_number: int, value: object, style: Style = CALCULATED,
             array: bool = False) -> None:
        """A calculated cell: grey, and typing in it is refused."""
        self.write(row, column_number, value, style, array)
        self.calculated.append(self.sheet.cell(row, column_number).coordinate)

    def row_of(self, row: int, first_column: int, values: Iterable[object], style: Style) -> None:
        for offset, value in enumerate(values):
            self.write(row, first_column + offset, value, style)

    def style_area(self, first_row: int, last_row: int, first_column: int, last_column: int,
                   style: Style) -> None:
        for row in range(first_row, last_row + 1):
            for column_number in range(first_column, last_column + 1):
                apply_style(self.sheet.cell(row, column_number), style)

    def guard(self, cells: Sequence[str] | None = None) -> None:
        """Refuse typing in the calculated cells (works in Excel and Google Sheets)."""
        guarded = cells if cells is not None else self.calculated
        validation = DataValidation(type="custom", formula1="FALSE", allow_blank=False,
                                    showErrorMessage=True,
                                    errorTitle=texts.CALCULATED_CELL_TITLE,
                                    error=texts.CALCULATED_CELL_MESSAGE)
        validation.sqref = " ".join(guarded)
        self.sheet.add_data_validation(validation)


def apply_style(cell: Cell, style: Style) -> None:
    cell.font, fill, cell.alignment = _openpyxl_styles(style)
    if fill:
        cell.fill = fill
    cell.number_format = style.number_format


@cache
def _openpyxl_styles(style: Style) -> tuple[Font, PatternFill | None, Alignment]:
    """Built once per look: the sheet has thousands of cells and a handful of looks."""
    font = Font(name=FONT_NAME, size=FONT_SIZE, bold=style.bold or None,
                color=TEXT_ON_FILL.get(style.fill) if style.fill else None)
    fill = PatternFill("solid", fgColor=style.fill) if style.fill else None
    return font, fill, Alignment(vertical="top", wrap_text=style.wrap or None)
