"""Builds the blank sheet from code (Builder): every formula follows from how many profiles the
sheet holds and which slots and lines its catalog lists, so a bigger sheet is the same code with
other numbers.

Formulas use nothing newer than Excel 2010 and nothing LibreOffice 24.2 lacks (no `_xlfn.`, no
dynamic arrays): `tests/test_sheet_in_libreoffice.py` recalculates what this module writes.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.worksheet.worksheet import Worksheet

from wwm_planner.adapters import sheet_texts as texts
from wwm_planner.adapters.sheet_version import SHEET_VERSION_CELL, version_label
from wwm_planner.adapters.xlsx_repository import (
    ARMOR_KIND, BASE_KIND, CATALOG_LINE_HEADER, CATALOG_TAB, CHANGES_HEADER, EXTRA_HEADER,
    GODSTAT_KIND, GUIDE_TOTAL_ROW, GUIDES_TAB, INVENTORY_TAB, KIND_HEADER, LINE_HEADERS,
    MISSING_HEADER, ON_HOLD_HEADER, ON_HOLD_VALUES, PATH_HEADER, PIECE_HEADER, RELAY_HEADER,
    RETUNED_LINE_HEADER, SLOT_HEADER, SUMMARY_TAB, WEAPON_KIND)
from wwm_planner.domain.lines import (LINES_PER_BUILD, MAX_FORMLESS, MIN_FORMLESS,
                                      ORIGIN_ONLY_BASE_LINES, PATH_GUIDE_ROWS, PATHS)
from wwm_planner.domain.slots import ARMOR_SLOTS, PIECES_PER_BUILD

# --- Tabs, headers and values the template shows ----------------------------------------------

BUILDS_TAB, STEPS_TAB, HISTORY_TAB = "Builds", "Steps", "History"
COMPARISON_TAB, HELP_TAB = "Comparison", "How to use"
TAB_ORDER = (SUMMARY_TAB, BUILDS_TAB, INVENTORY_TAB, STEPS_TAB, HISTORY_TAB, COMPARISON_TAB,
             GUIDES_TAB, CATALOG_TAB, HELP_TAB)

PROFILE_COLUMN_HEADER = "Profile (in priority order)"
SUMMARY_HEADERS = (PROFILE_COLUMN_HEADER, "Pieces", "Lines", CHANGES_HEADER, EXTRA_HEADER,
                   MISSING_HEADER, "Check", ON_HOLD_HEADER, PATH_HEADER)
IN_GAME_NAME_HEADER, NOTES_HEADER = "In-game name", "Notes"
STATUS_HEADER = "Status"
INVENTORY_HEADERS_BEFORE_PROFILES = (PIECE_HEADER, SLOT_HEADER, "Tier", RELAY_HEADER,
                                     *LINE_HEADERS, RETUNED_LINE_HEADER)
INVENTORY_HEADERS_AFTER_PROFILES = (IN_GAME_NAME_HEADER, NOTES_HEADER, "Values (game order)")
BUILD_PIECE_HEADERS = (PIECE_HEADER, SLOT_HEADER, *LINE_HEADERS, RETUNED_LINE_HEADER,
                       IN_GAME_NAME_HEADER, NOTES_HEADER)
BUILD_STEP_HEADERS = ("Pending step", "Piece", "Line to change", "Looking for",
                      "Also works / effect", "Available")
STEP_HEADERS = ("For", STATUS_HEADER, "Available", "Piece", "Line R today", "Looking for", "Also works",
                "Result", "Last retune", "Step")
HISTORY_HEADERS = tuple(header for header in STEP_HEADERS if header != "Available")
COMPARISON_LABELS = ("Profile", "Pieces marked", "Changes", "Lines counted")
COMPARISON_HEADERS = ("Line", "Guide", "You have", "Difference", "What it means")
GUIDE_LINE_HEADER, ORIGIN_ONLY_HEADER = "Line", "Origin only (†)"
ORIGIN_ONLY_YES, ORIGIN_ONLY_NO = "Yes", "No"
# The Relay dropdown starts with the usual answer (most pieces are not relayed); same values as
# RELAY_VALUES, which the reader accepts.
RELAY_DROPDOWN = ("No", "Yes", "Origin")
STATUS_VALUES = ("Pending", "Done", "Discarded")
PENDING_STATUS = STATUS_VALUES[0]
SEARCH_PREFIX = "SEARCH"
NO_PENDING_STEPS = "No pending steps"

TEMPLATE_PROFILE_SLOTS = 8
PROFILE_KINDS = ("PvE", "PvP")


def example_profiles(count: int) -> tuple[str, ...]:
    """Example names the player writes over: Build 1 PvE, Build 1 PvP, Build 2 PvE…"""
    kinds = len(PROFILE_KINDS)
    return tuple(f"Build {index // kinds + 1} {PROFILE_KINDS[index % kinds]}"
                 for index in range(count))


EXAMPLE_PROFILES = example_profiles(TEMPLATE_PROFILE_SLOTS)

# The template's catalog, in the order of its dropdowns and Guides rows.
TEMPLATE_WEAPONS = ("Fan", "Umbrella", "Mo Blade", "Spear", "Drum", "Sword", "Dual Blades",
                    "Rope Dart", "Heng Blade", "Dual Spears", "Gauntlets")
# A weapon's % line is added only with its exact in-game name: Art of Sword DMG Boost is the
# only one confirmed beyond the sheet's first ones.
TEMPLATE_GODSTATS = ("All Martial", "All Mystic", "Single-Target Mystic", "Area Mystic",
                     "DMG vs Boss", "Vs. Player", "Fan %", "Umbrella %", "Mo Blade %",
                     "Art of Drum", "Art of Sword DMG Boost")
# Base lines around the godstats, as the Guides rows show them. Formless has no row: it counts as
# the Max or Min of the path in the Summary column "Path" (the dropdown lists it).
GUIDE_ROWS_BEFORE_GODSTATS = (
    "Max Phys", "Power", "Crit", "Agility", "Precision", "Min Phys", "Momentum", "Affinity",
    "Max Stonesplit", "Max Silkbind", "Min Silkbind", "Max Bellstrike", "Min Bellstrike",
    "Max Bamboocut", "Min Stonesplit", "Min Bamboocut")
GUIDE_ROWS_AFTER_GODSTATS = ("Body", "Physical Defense", "Max HP")

# The Catalog tab: (header, column) of each list. A blank column keeps the two Kind columns apart.
CATALOG_SLOT_COLUMN, CATALOG_LINE_COLUMN = 1, 4
CATALOG_RELAY_COLUMN, CATALOG_STATUS_COLUMN = 7, 8
# Rows below the fixed ones where the player adds weapons and godstats (dropdown on Kind).
CATALOG_LAST_ROW = 100

# --- Sizes ----------------------------------------------------------------------------------

INVENTORY_PIECE_ROWS = 302      # pieces the inventory holds (rows 2 to 303)
STEP_ROWS = 128                 # steps the Steps tab formats (rows 2 to 129)
STEP_ROWS_READ = 208            # steps the Builds tab reads (rows 2 to 209)
HISTORY_ROWS = 199              # rows 2 to 200
BUILD_PIECE_ROWS = 10           # pieces a build block lists: 8 plus room for mistakes
BUILD_STEP_ROWS = 4             # pending steps a build block lists
# A build block: title, piece headers, pieces, step headers, steps, one blank row.
BUILD_BLOCK_ROWS = 1 + 1 + BUILD_PIECE_ROWS + 1 + BUILD_STEP_ROWS + 1
NOT_FOUND_ROW = "10^6"          # SMALL() key for a row that does not match: after every real row
MID_START, MID_LENGTH = 3, 2000  # drop the leading ", " of a joined list
EXCEL_FORMULA_LIMIT = 8192

# --- Positions ------------------------------------------------------------------------------

SUMMARY_FIRST_PROFILE_ROW = 4
SUMMARY_ON_HOLD_COLUMN = SUMMARY_HEADERS.index(ON_HOLD_HEADER) + 1
SUMMARY_PATH_COLUMN = SUMMARY_HEADERS.index(PATH_HEADER) + 1
INVENTORY_FIRST_PROFILE_COLUMN = len(INVENTORY_HEADERS_BEFORE_PROFILES) + 1
GUIDES_FIRST_PROFILE_COLUMN = 2
COMPARISON_FIRST_LINE_ROW = 8

# --- Look -----------------------------------------------------------------------------------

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


@dataclass(frozen=True)
class SheetLayout:
    """What a sheet holds: its profile slots (example names) and its catalog, in sheet order.
    rows_before_godstats: other than the default only to describe an older sheet (--resize)."""

    profiles: tuple[str, ...] = EXAMPLE_PROFILES
    weapons: tuple[str, ...] = TEMPLATE_WEAPONS
    godstats: tuple[str, ...] = TEMPLATE_GODSTATS
    rows_before_godstats: tuple[str, ...] = GUIDE_ROWS_BEFORE_GODSTATS

    @property
    def profile_count(self) -> int:
        return len(self.profiles)

    @property
    def slots(self) -> tuple[str, ...]:
        """The armor slots (fixed by the game), then the weapons."""
        return (*ARMOR_SLOTS, *self.weapons)

    @property
    def guide_rows(self) -> tuple[str, ...]:
        return (*self.rows_before_godstats, *self.godstats, *GUIDE_ROWS_AFTER_GODSTATS)

    @property
    def lines(self) -> tuple[str, ...]:
        """Every line a piece can have: the base lines (fixed by the game), then the godstats."""
        return (*BASE_LINE_ORDER, *self.godstats)


def _base_line_order() -> tuple[str, ...]:
    """The base lines in the order of the Guides rows, with the Formless lines, which have none:
    the Max before the paths' lines and the Min after them."""
    first_path_row = min(GUIDE_ROWS_BEFORE_GODSTATS.index(row) for row in PATH_GUIDE_ROWS)
    return (*GUIDE_ROWS_BEFORE_GODSTATS[:first_path_row], MAX_FORMLESS,
            *GUIDE_ROWS_BEFORE_GODSTATS[first_path_row:], MIN_FORMLESS, *GUIDE_ROWS_AFTER_GODSTATS)


BASE_LINE_ORDER = _base_line_order()


# --- References -----------------------------------------------------------------------------

def column(number: int) -> str:
    return get_column_letter(number)


def absolute(tab: str | None, first_column: int, first_row: int, last_column: int,
             last_row: int) -> str:
    sheet = f"'{tab}'!" if tab else ""
    return (f"{sheet}${column(first_column)}${first_row}:"
            f"${column(last_column)}${last_row}")


class References:
    """The ranges the formulas share, for one layout."""

    def __init__(self, layout: SheetLayout) -> None:
        count = layout.profile_count
        self.layout = layout
        self.last_profile_row = SUMMARY_FIRST_PROFILE_ROW + count - 1
        self.inventory_last_row = 1 + INVENTORY_PIECE_ROWS
        self.inventory_last_profile_column = INVENTORY_FIRST_PROFILE_COLUMN + count - 1
        self.guides_last_profile_column = GUIDES_FIRST_PROFILE_COLUMN + count - 1
        self.guides_last_row = 1 + len(layout.guide_rows)
        self.summary_duplicate_row = self.last_profile_row + 2
        self.summary_difference_header_row = self.summary_duplicate_row + 2
        self.summary_first_difference_row = self.summary_difference_header_row + 1
        self.summary_last_difference_row = (self.summary_difference_header_row
                                            + len(layout.guide_rows))
        self.summary_last_difference_column = 1 + count

    def summary_profiles(self, column_letter: str = "A") -> str:
        number = ord(column_letter) - ord("A") + 1
        return absolute(SUMMARY_TAB, number, SUMMARY_FIRST_PROFILE_ROW, number,
                        self.last_profile_row)

    @property
    def inventory_boxes(self) -> str:
        return absolute(INVENTORY_TAB, INVENTORY_FIRST_PROFILE_COLUMN, 2,
                        self.inventory_last_profile_column, self.inventory_last_row)

    @property
    def inventory_box_headers(self) -> str:
        return absolute(INVENTORY_TAB, INVENTORY_FIRST_PROFILE_COLUMN, 1,
                        self.inventory_last_profile_column, 1)

    def inventory_column(self, number: int) -> str:
        return absolute(INVENTORY_TAB, number, 2, number, self.inventory_last_row)

    @property
    def inventory_lines(self) -> str:
        first = INVENTORY_HEADERS_BEFORE_PROFILES.index(LINE_HEADERS[0]) + 1
        return absolute(INVENTORY_TAB, first, 2, first + len(LINE_HEADERS) - 1,
                        self.inventory_last_row)

    def boxes_of(self, profile: str) -> str:
        """The checkbox column of a profile, found by its name in the Inventory header."""
        return f"INDEX({self.inventory_boxes},0,MATCH({profile},{self.inventory_box_headers},0))"

    @property
    def guide_counts(self) -> str:
        return absolute(GUIDES_TAB, GUIDES_FIRST_PROFILE_COLUMN, 2,
                        self.guides_last_profile_column, self.guides_last_row)

    @property
    def guide_names(self) -> str:
        return absolute(GUIDES_TAB, 1, 2, 1, self.guides_last_row)

    @property
    def guide_headers(self) -> str:
        return absolute(GUIDES_TAB, GUIDES_FIRST_PROFILE_COLUMN, 1,
                        self.guides_last_profile_column, 1)

    def guide_count(self, line: str, profile: str) -> str:
        return (f"IFERROR(INDEX({self.guide_counts},MATCH({line},{self.guide_names},0),"
                f"MATCH({profile},{self.guide_headers},0))+0,0)")

    def path_of(self, profile: str) -> str:
        """The path selected for a profile in Summary (empty text or 0 when there is none)."""
        return (f"INDEX({self.summary_profiles(column(SUMMARY_PATH_COLUMN))},"
                f"MATCH({profile},{self.summary_profiles()},0))")

    def lines_counted(self, line: str, profile: str) -> str:
        """Lines of the profile's pieces that count in a Guides row: the line itself, plus Formless
        when the row is the Max or Min of the build's path. "Max " and "Min " are 4 characters."""
        kind = f"LEFT({line},4)"
        return (f"SUMPRODUCT(({self.boxes_of(profile)}=TRUE)*(({self.inventory_lines}={line})"
                f'+({line}={kind}&{self.path_of(profile)})*({self.inventory_lines}={kind}&"Formless")))')

    def path_is_needed(self, profile: str) -> str:
        """More than 0 when the build has Formless lines or its guide asks for path lines: the
        same rule as the optimizer's (domain/validation.py)."""
        lines = self.inventory_lines
        rows = ",".join(f'"{row}"' for row in GUIDE_ROWS_BEFORE_GODSTATS if row in PATH_GUIDE_ROWS)
        return (f'SUMPRODUCT(({self.boxes_of(profile)}=TRUE)*(({lines}="{MAX_FORMLESS}")'
                f'+({lines}="{MIN_FORMLESS}")))'
                f"+SUMPRODUCT(SUMIF({self.guide_names},{{{rows}}},"
                f"INDEX({self.guide_counts},0,MATCH({profile},{self.guide_headers},0))))")


def profile_name_formula(tab_row: int) -> str:
    """A header that shows a Summary profile name, blank when the slot is unused."""
    return f"=IF('{SUMMARY_TAB}'!A{tab_row}=\"\",\"\",'{SUMMARY_TAB}'!A{tab_row})"


def checked(formula: str) -> str:
    if len(formula) > EXCEL_FORMULA_LIMIT:
        raise ValueError(f"A formula is {len(formula)} characters long, over Excel's "
                         f"{EXCEL_FORMULA_LIMIT}: the sheet has too many guide rows")
    return formula


# --- Writing ----------------------------------------------------------------------------------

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


def apply_style(cell, style: Style) -> None:
    cell.font = Font(name=FONT_NAME, size=FONT_SIZE, bold=style.bold or None,
                     color=TEXT_ON_FILL.get(style.fill) if style.fill else None)
    if style.fill:
        cell.fill = PatternFill("solid", fgColor=style.fill)
    cell.alignment = Alignment(vertical="top", wrap_text=style.wrap or None)
    cell.number_format = style.number_format


def dropdown(sheet: Worksheet, catalog_column: int, count: int, area: str) -> None:
    """A dropdown with the values of one Catalog list (header in row 1)."""
    validation = DataValidation(type="list",
                                formula1=absolute(CATALOG_TAB, catalog_column, 2, catalog_column,
                                                  1 + count),
                                allow_blank=True)
    validation.sqref = area
    sheet.add_data_validation(validation)


# --- Tabs -----------------------------------------------------------------------------------

def build_workbook(layout: SheetLayout = SheetLayout()) -> Workbook:
    """The blank sheet for this layout."""
    workbook = Workbook()
    workbook.remove(workbook.active)
    references = References(layout)
    for tab in TAB_ORDER:
        sheet = workbook.create_sheet(tab)
        sheet.sheet_properties.tabColor = TAB_COLORS[tab]
        for letter, width in COLUMN_WIDTHS.get(tab, {}).items():
            sheet.column_dimensions[letter].width = width
    _summary(workbook[SUMMARY_TAB], references)
    _builds(workbook[BUILDS_TAB], references)
    _inventory(workbook[INVENTORY_TAB], references)
    _steps(workbook[STEPS_TAB])
    _history(workbook[HISTORY_TAB])
    _comparison(workbook[COMPARISON_TAB], references)
    _guides(workbook[GUIDES_TAB], references)
    _help(workbook[HELP_TAB], references)
    write_catalog(workbook[CATALOG_TAB], layout)
    workbook.active = 0
    return workbook


def _summary(sheet: Worksheet, references: References) -> None:
    layout, tab = references.layout, TabWriter(sheet)
    path = column(SUMMARY_PATH_COLUMN)
    tab.write(1, 1, texts.SUMMARY_TITLE, TITLE)
    tab.calc(*SHEET_VERSION_CELL, version_label())
    tab.row_of(3, 1, SUMMARY_HEADERS, HEADER)
    difference_names = absolute(None, 2, references.summary_difference_header_row,
                                references.summary_last_difference_column,
                                references.summary_difference_header_row)
    for offset, name in enumerate(layout.profiles):
        row = SUMMARY_FIRST_PROFILE_ROW + offset
        profile = f"$A{row}"
        tab.write(row, 1, name, FIRST_TO_FILL)
        boxes = references.boxes_of(profile)
        tab.calc(row, 2, f'=IF({profile}="","",SUMPRODUCT(--({boxes}=TRUE)))', array=True)
        tab.calc(row, 3, f'=IF({profile}="","",SUMPRODUCT(({boxes}=TRUE)*'
                         f'({references.inventory_lines}<>"")))', array=True)
        differences = absolute(None, 2, references.summary_first_difference_row,
                               references.summary_last_difference_column,
                               references.summary_last_difference_row)
        column_of = f"INDEX({differences},0,MATCH({profile},{difference_names},0))"
        tab.calc(row, 4, f'=IF({profile}="","",MAX(SUMIF({column_of},">0"),'
                         f'-SUMIF({column_of},"<0")))')
        tab.calc(row, 5, _joined_differences(references, profile, extra=True))
        tab.calc(row, 6, _joined_differences(references, profile, extra=False))
        tab.calc(row, 7, f'=IF({profile}="","",IF(AND(B{row}={PIECES_PER_BUILD},'
                         f'C{row}={LINES_PER_BUILD}),IF({path}{row}<>"","OK",'
                         f'IF({references.path_is_needed(profile)}>0,"{texts.CHECK_PATH}","OK")),'
                         f'"Check: "&B{row}&" pieces and "&C{row}'
                         f'&" lines (must be {PIECES_PER_BUILD} and {LINES_PER_BUILD})"))', array=True)
        tab.write(row, SUMMARY_ON_HOLD_COLUMN, None, PLAIN)
        tab.write(row, SUMMARY_PATH_COLUMN, None, PLAIN)
    for letter, values in ((column(SUMMARY_ON_HOLD_COLUMN), ON_HOLD_VALUES), (path, PATHS)):
        validation = DataValidation(type="list", formula1=f'"{",".join(values)}"',
                                    allow_blank=True)
        validation.sqref = (f"{letter}{SUMMARY_FIRST_PROFILE_ROW}:"
                            f"{letter}{references.last_profile_row}")
        sheet.add_data_validation(validation)
    duplicate_row = references.summary_duplicate_row
    names = references.inventory_column(1)
    tab.write(duplicate_row, 1, texts.DUPLICATE_PIECES_LABEL, PLAIN)
    tab.calc(duplicate_row, 2, f'=SUMPRODUCT(({names}<>"")*(COUNTIF({names},{names})>1))',
             array=True)
    tab.calc(duplicate_row, 3, f'=IF(B{duplicate_row}=0,"OK","Check: duplicate piece names in '
                               f'{INVENTORY_TAB}")')
    header_row = references.summary_difference_header_row
    tab.write(header_row, 1, texts.DIFFERENCE_TABLE_LABEL, HEADER)
    for offset in range(layout.profile_count):
        profile_row = SUMMARY_FIRST_PROFILE_ROW + offset
        tab.calc(header_row, 2 + offset, f'=IF($A${profile_row}="","",$A${profile_row})',
                 CALCULATED_HEADER)
    for offset in range(len(layout.guide_rows)):
        row = references.summary_first_difference_row + offset
        tab.calc(row, 1, f"='{GUIDES_TAB}'!A{2 + offset}")
        for profile_offset in range(layout.profile_count):
            letter = column(2 + profile_offset)
            tab.calc(row, 2 + profile_offset,
                     _difference_formula(references, f"{letter}${header_row}", f"$A{row}"),
                     array=True)
    tab.guard()


def _joined_differences(references: References, profile: str, extra: bool) -> str:
    """'2 Max Phys, 1 Crit': every row of the difference table over (extra) or under the guide."""
    comparison, sign = (">0", "") if extra else ("<0", "-")
    header = absolute(None, 2, references.summary_difference_header_row,
                      references.summary_last_difference_column,
                      references.summary_difference_header_row)
    parts = []
    for row in range(references.summary_first_difference_row,
                     references.summary_last_difference_row + 1):
        value = (f"INDEX({absolute(None, 2, row, references.summary_last_difference_column, row)}"
                 f",MATCH({profile},{header},0))")
        parts.append(f'IF({value}{comparison},", "&{sign}{value}&" "&$A${row},"")')
    return f'=IF({profile}="","",MID({"&".join(parts)},{MID_START},{MID_LENGTH}))'


def _difference_formula(references: References, profile: str, line: str) -> str:
    """Lines the profile's pieces have minus what its guide asks for, for one guide row."""
    return (f'=IF({profile}="","",{references.lines_counted(line, profile)}'
            f"-{references.guide_count(line, profile)})")


def _builds(sheet: Worksheet, references: References) -> None:
    tab = TabWriter(sheet)
    count = references.layout.profile_count
    profiles = references.summary_profiles()
    block_offset = BUILD_BLOCK_ROWS - 1
    for block in range(count):
        title_row = 1 + block * BUILD_BLOCK_ROWS
        profile = f"$A${title_row}"
        tab.write(title_row, 1, f'=IF(INDEX({profiles},(ROW()+{block_offset})/{BUILD_BLOCK_ROWS})'
                                f'="","",INDEX({profiles},(ROW()+{block_offset})/'
                                f'{BUILD_BLOCK_ROWS}))', CALCULATED_HEADER)
        tab.write(title_row, 2, _build_status(references, title_row), CALCULATED_HEADER)
        tab.row_of(title_row + 1, 1, BUILD_PIECE_HEADERS, CALCULATED_HEADER)
        boxes = f"({references.boxes_of(profile)}=TRUE)"
        row_numbers = f"(ROW({references.inventory_column(1)})-1)"
        sources = [1, 2, *range(5, 5 + len(LINE_HEADERS) + 1),
                   references.inventory_last_profile_column + 1,
                   references.inventory_last_profile_column + 2]
        for piece in range(1, BUILD_PIECE_ROWS + 1):
            for offset, source in enumerate(sources):
                tab.write(title_row + 1 + piece, 1 + offset,
                          f'=IF({profile}="","",IFERROR(INDEX('
                          f'{references.inventory_column(source)},SUMPRODUCT(SMALL({boxes}*'
                          f'{row_numbers}+(1-{boxes})*{NOT_FOUND_ROW},{piece})))&"",""))',
                          CALCULATED)
        step_header_row = title_row + 2 + BUILD_PIECE_ROWS
        tab.row_of(step_header_row, 1, BUILD_STEP_HEADERS, CALCULATED_HEADER)
        _build_steps(tab, profile, step_header_row)
    last_row = count * BUILD_BLOCK_ROWS - 1
    tab.style_area(1, last_row, 1, len(BUILD_PIECE_HEADERS), CALCULATED)
    for block in range(count):
        title_row = 1 + block * BUILD_BLOCK_ROWS
        for row, width in ((title_row, 2), (title_row + 1, len(BUILD_PIECE_HEADERS)),
                           (title_row + 2 + BUILD_PIECE_ROWS, len(BUILD_STEP_HEADERS))):
            tab.style_area(row, row, 1, width, CALCULATED_HEADER)
    tab.guard([f"A1:{column(len(BUILD_PIECE_HEADERS))}{last_row}"])


def _build_status(references: References, title_row: int) -> str:
    profile = f"$A{title_row}"
    names = references.summary_profiles()

    def summary(letter: str) -> str:
        return f"INDEX({references.summary_profiles(letter)},MATCH({profile},{names},0))"

    return (f'=IF($A${title_row}="","","{CHANGES_HEADER}: "&{summary("D")}'
            f'&IF({summary("E")}="",""," · {EXTRA_HEADER}: "&{summary("E")})'
            f'&IF({summary("F")}="",""," · {MISSING_HEADER}: "&{summary("F")}))')


def _build_steps(tab: TabWriter, profile: str, header_row: int) -> None:
    last = 1 + STEP_ROWS_READ

    def steps(letter: str) -> str:
        number = ord(letter) - ord("A") + 1
        return absolute(STEPS_TAB, number, 2, number, last)

    matches = (f'(({steps("B")}="{PENDING_STATUS}")*ISNUMBER(SEARCH(", "&{profile}&",",'
               f'", "&{steps("A")}&",")))')
    row_numbers = f"(ROW({steps('A')})-1)"
    for step in range(1, BUILD_STEP_ROWS + 1):
        for offset, letter in enumerate("JDEFGC"):
            empty = NO_PENDING_STEPS if step == 1 and offset == 0 else ""
            tab.write(header_row + step, 1 + offset,
                      f'=IF({profile}="","",IFERROR(INDEX({steps(letter)},SUMPRODUCT(SMALL('
                      f'{matches}*{row_numbers}+(1-{matches})*{NOT_FOUND_ROW},{step})))&"",'
                      f'"{empty}"))', CALCULATED)


def _inventory(sheet: Worksheet, references: References) -> None:
    layout, tab = references.layout, TabWriter(sheet)
    tab.row_of(1, 1, INVENTORY_HEADERS_BEFORE_PROFILES, HEADER)
    for offset in range(layout.profile_count):
        tab.calc(1, INVENTORY_FIRST_PROFILE_COLUMN + offset,
                 profile_name_formula(SUMMARY_FIRST_PROFILE_ROW + offset), CALCULATED_HEADER)
    tab.row_of(1, references.inventory_last_profile_column + 1, INVENTORY_HEADERS_AFTER_PROFILES,
               HEADER)
    for row in range(2, references.inventory_last_row + 1):
        for column_number in range(INVENTORY_FIRST_PROFILE_COLUMN,
                                   references.inventory_last_profile_column + 1):
            tab.write(row, column_number, False, PLAIN)
    sheet.freeze_panes = "B2"
    last = references.inventory_last_row
    dropdown(sheet, CATALOG_SLOT_COLUMN, len(layout.slots), f"B2:B{last}")
    first_line = column(INVENTORY_HEADERS_BEFORE_PROFILES.index(LINE_HEADERS[0]) + 1)
    last_line = column(INVENTORY_HEADERS_BEFORE_PROFILES.index(LINE_HEADERS[-1]) + 1)
    dropdown(sheet, CATALOG_LINE_COLUMN, len(layout.lines), f"{first_line}2:{last_line}{last}")
    relay = column(INVENTORY_HEADERS_BEFORE_PROFILES.index(RELAY_HEADER) + 1)
    dropdown(sheet, CATALOG_RELAY_COLUMN, len(RELAY_DROPDOWN), f"{relay}2:{relay}{last}")
    tab.guard()


def _steps(sheet: Worksheet) -> None:
    tab = TabWriter(sheet)
    tab.row_of(1, 1, STEP_HEADERS, HEADER)
    last = 1 + STEP_ROWS
    for row in range(2, last + 1):
        tab.calc(row, 3, f'=IF(J{row}="","",IF(LEFT(D{row},{len(SEARCH_PREFIX)})='
                         f'"{SEARCH_PREFIX}","—",IF(B{row}<>"{PENDING_STATUS}","",IF(I{row}="",'
                         f'"Available now",IF(TODAY()>=I{row}+3,"Available now","From "&YEAR(I{row}+3)'
                         f'&"-"&TEXT(MONTH(I{row}+3),"00")&"-"&TEXT(DAY(I{row}+3),"00"))))))')
    tab.style_area(2, last, 4, 8, WRAPPED)
    tab.style_area(2, last, 9, 9, DATE)
    dropdown(sheet, CATALOG_STATUS_COLUMN, len(STATUS_VALUES), f"B2:B{last}")
    tab.guard([f"C2:C{last}"])


def _history(sheet: Worksheet) -> None:
    tab = TabWriter(sheet)
    tab.row_of(1, 1, HISTORY_HEADERS, HEADER)
    last = 1 + HISTORY_ROWS
    tab.style_area(2, last, 3, 7, WRAPPED)
    tab.style_area(2, last, 8, 8, DATE)


def _comparison(sheet: Worksheet, references: References) -> None:
    layout, tab = references.layout, TabWriter(sheet)
    first, last = COMPARISON_FIRST_LINE_ROW, COMPARISON_FIRST_LINE_ROW + len(layout.guide_rows) - 1
    tab.write(1, 1, COMPARISON_LABELS[0], PLAIN)
    tab.write(1, 2, layout.profiles[0], FIRST_TO_FILL)
    tab.write(1, 3, "Guide", PLAIN)
    tab.calc(1, 4, "=$B$1")
    tab.write(2, 1, COMPARISON_LABELS[1], PLAIN)
    tab.calc(2, 2, f"=SUMPRODUCT(--({references.boxes_of('$B$1')}=TRUE))", array=True)
    tab.write(3, 1, COMPARISON_LABELS[2], PLAIN)
    tab.calc(3, 2, f'=MAX(SUMIF(D{first}:D{last},">0"),-SUMIF(D{first}:D{last},"<0"))')
    tab.write(4, 1, COMPARISON_LABELS[3], PLAIN)
    tab.calc(4, 2, f"=SUM(C{first}:C{last})")
    tab.write(5, 1, texts.COMPARISON_HELP_TITLE, PLAIN)
    tab.write(5, 2, texts.COMPARISON_HELP, PLAIN)
    tab.row_of(first - 1, 1, COMPARISON_HEADERS, HEADER)
    for offset in range(len(layout.guide_rows)):
        row = first + offset
        tab.calc(row, 1, f"='{GUIDES_TAB}'!A{2 + offset}")
        tab.calc(row, 2, f"={references.guide_count(f'$A{row}', '$D$1')}")
        tab.calc(row, 3, f"={references.lines_counted(f'$A{row}', '$B$1')}", array=True)
        tab.calc(row, 4, f"=C{row}-B{row}")
        tab.calc(row, 5, f'=IF(D{row}=0,"",IF(D{row}>0,"Extra "&D{row},"Missing "&-D{row}))')
    total = last + 1
    tab.write(total, 1, GUIDE_TOTAL_ROW, PLAIN)
    tab.calc(total, 2, f"=SUM(B{first}:B{last})")
    tab.calc(total, 3, f"=SUM(C{first}:C{last})")
    tab.guard()


def _guides(sheet: Worksheet, references: References) -> None:
    layout, tab = references.layout, TabWriter(sheet)
    tab.write(1, 1, GUIDE_LINE_HEADER, HEADER)
    for offset in range(layout.profile_count):
        tab.calc(1, GUIDES_FIRST_PROFILE_COLUMN + offset,
                 profile_name_formula(SUMMARY_FIRST_PROFILE_ROW + offset), CALCULATED_HEADER)
    origin_column = references.guides_last_profile_column + 1
    tab.write(1, origin_column, ORIGIN_ONLY_HEADER, HEADER)
    origin_only = set(ORIGIN_ONLY_BASE_LINES) | set(layout.godstats)
    for offset, line in enumerate(layout.guide_rows):
        tab.write(2 + offset, 1, line, PLAIN)
        tab.write(2 + offset, origin_column,
                  ORIGIN_ONLY_YES if line in origin_only else ORIGIN_ONLY_NO, PLAIN)
    total = references.guides_last_row + 1
    tab.write(total, 1, GUIDE_TOTAL_ROW, PLAIN)
    for offset in range(layout.profile_count):
        letter = column(GUIDES_FIRST_PROFILE_COLUMN + offset)
        tab.calc(total, GUIDES_FIRST_PROFILE_COLUMN + offset,
                 f'=IF({letter}$1="","",SUM({letter}2:{letter}{references.guides_last_row}))')
    for offset, text in enumerate(texts.GUIDES_HELP):
        tab.write(total + 2 + offset, 1, text, PLAIN)
    tab.guard()


def _help(sheet: Worksheet, references: References) -> None:
    tab = TabWriter(sheet)
    tab.row_of(1, 1, texts.HELP_HEADERS, HEADER)
    for offset, (topic, text) in enumerate(texts.HELP_ROWS):
        tab.write(2 + offset, 1, topic, PLAIN)
        tab.write(2 + offset, 2, text.format(first_profile_row=SUMMARY_FIRST_PROFILE_ROW,
                                             last_profile_row=references.last_profile_row),
                  WRAPPED)


def write_catalog(sheet: Worksheet, layout: SheetLayout) -> None:
    """The lists the dropdowns offer. The game's own (armor slots, base lines, Relay, Status)
    are grey and refuse typing; the weapons and godstats below them are the player's."""
    tab = TabWriter(sheet)
    lists = ((CATALOG_SLOT_COLUMN, SLOT_HEADER, ARMOR_KIND, ARMOR_SLOTS, WEAPON_KIND,
              layout.weapons),
             (CATALOG_LINE_COLUMN, CATALOG_LINE_HEADER, BASE_KIND, BASE_LINE_ORDER, GODSTAT_KIND,
              layout.godstats))
    for first_column, header, fixed_kind, fixed, added_kind, added in lists:
        tab.row_of(1, first_column, (header, KIND_HEADER), HEADER)
        for row, name in enumerate(fixed, start=2):
            tab.calc(row, first_column, name)
            tab.calc(row, first_column + 1, fixed_kind)
        first_added = 2 + len(fixed)
        for row, name in enumerate(added, start=first_added):
            tab.write(row, first_column, name, PLAIN)
            tab.write(row, first_column + 1, added_kind, PLAIN)
        kind = column(first_column + 1)
        validation = DataValidation(type="list", formula1=f'"{added_kind}"', allow_blank=True)
        validation.sqref = f"{kind}{first_added}:{kind}{CATALOG_LAST_ROW}"
        sheet.add_data_validation(validation)
    for first_column, header, values in ((CATALOG_RELAY_COLUMN, RELAY_HEADER, RELAY_DROPDOWN),
                                         (CATALOG_STATUS_COLUMN, STATUS_HEADER, STATUS_VALUES)):
        tab.write(1, first_column, header, HEADER)
        for row, value in enumerate(values, start=2):
            tab.calc(row, first_column, value)
    tab.guard()
