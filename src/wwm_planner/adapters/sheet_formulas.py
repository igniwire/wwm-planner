"""The formulas of the sheet. They follow from the layout, so a bigger sheet has the same formulas
with other ranges.

They use nothing newer than Excel 2010 and nothing LibreOffice 24.2 lacks (no `_xlfn.`, no dynamic
arrays): `tests/test_sheet_in_libreoffice.py` recalculates them.
"""
from __future__ import annotations

from openpyxl.utils import get_column_letter

from wwm_planner.adapters.sheet_layout import SheetLayout
from wwm_planner.adapters.sheet_schema import (
    CHANGES_HEADER,
    EXTRA_HEADER,
    GUIDE_ROWS_BEFORE_GODSTATS,
    GUIDES_FIRST_PROFILE_COLUMN,
    GUIDES_TAB,
    INVENTORY_FIRST_PROFILE_COLUMN,
    INVENTORY_HEADERS_AFTER_PROFILES,
    INVENTORY_HEADERS_BEFORE_PROFILES,
    INVENTORY_PIECE_ROWS,
    INVENTORY_TAB,
    LINE_HEADERS,
    MISSING_HEADER,
    PATH_HEADER,
    STEP_HEADERS,
    STEP_ROWS_READ,
    STEPS_TAB,
    SUMMARY_FIRST_PROFILE_ROW,
    SUMMARY_HEADERS,
    SUMMARY_TAB,
    column_of,
)
from wwm_planner.domain.lines import MAX_FORMLESS, MIN_FORMLESS, PATH_GUIDE_ROWS

NOT_FOUND_ROW = "10^6"          # SMALL() key for a row that does not match: after every real row
MID_START, MID_LENGTH = 3, 2000  # drop the leading ", " of a joined list
EXCEL_FORMULA_LIMIT = 8192
# A path line is its kind ("Max " or "Min ") and a name; Formless is the name of the wildcard's.
KIND_LENGTH = len("Max ")
FORMLESS = MAX_FORMLESS[KIND_LENGTH:]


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

    def summary_column(self, number: int) -> str:
        """A Summary column, in the rows of the profiles."""
        return absolute(SUMMARY_TAB, number, SUMMARY_FIRST_PROFILE_ROW, number,
                        self.last_profile_row)

    @property
    def summary_profiles(self) -> str:
        return self.summary_column(1)

    def summary_value(self, header: str, profile: str) -> str:
        """What the Summary says under a header for a profile."""
        return (f"INDEX({self.summary_column(column_of(SUMMARY_HEADERS, header))},"
                f"MATCH({profile},{self.summary_profiles},0))")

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

    def inventory_column_under(self, header: str) -> str:
        if header in INVENTORY_HEADERS_BEFORE_PROFILES:
            return self.inventory_column(column_of(INVENTORY_HEADERS_BEFORE_PROFILES, header))
        return self.inventory_column(self.inventory_last_profile_column
                                     + column_of(INVENTORY_HEADERS_AFTER_PROFILES, header))

    @property
    def inventory_lines(self) -> str:
        first = column_of(INVENTORY_HEADERS_BEFORE_PROFILES, LINE_HEADERS[0])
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
        return self.summary_value(PATH_HEADER, profile)

    def lines_counted(self, line: str, profile: str) -> str:
        """Lines of the profile's pieces that count in a Guides row: the line itself, plus Formless
        when the row is the Max or Min of the build's path."""
        kind = f"LEFT({line},{KIND_LENGTH})"
        return (f"SUMPRODUCT(({self.boxes_of(profile)}=TRUE)*(({self.inventory_lines}={line})"
                f'+({line}={kind}&{self.path_of(profile)})*({self.inventory_lines}={kind}&"{FORMLESS}")))')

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


def joined_differences(references: References, profile: str, extra: bool) -> str:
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


def difference_formula(references: References, profile: str, line: str) -> str:
    """Lines the profile's pieces have minus what its guide asks for, for one guide row."""
    return (f'=IF({profile}="","",{references.lines_counted(line, profile)}'
            f"-{references.guide_count(line, profile)})")


def build_status(references: References, title_row: int) -> str:
    """'Changes today: 2 · Extra: … · Missing: …', the title of a build block."""
    profile = f"$A{title_row}"
    changes, extra, missing = (references.summary_value(header, profile)
                               for header in (CHANGES_HEADER, EXTRA_HEADER, MISSING_HEADER))
    return (f'=IF($A${title_row}="","","{CHANGES_HEADER}: "&{changes}'
            f'&IF({extra}="",""," · {EXTRA_HEADER}: "&{extra})'
            f'&IF({missing}="",""," · {MISSING_HEADER}: "&{missing}))')


def steps_column(header: str) -> str:
    """A Steps column, in the rows the Builds tab reads."""
    number = column_of(STEP_HEADERS, header)
    return absolute(STEPS_TAB, number, 2, number, 1 + STEP_ROWS_READ)


def nth_match(source: str, matches: str, row_numbers: str, position: int) -> str:
    """The value of `source` in the nth row where `matches` is true (an error when there is none)."""
    return (f"INDEX({source},SUMPRODUCT(SMALL({matches}*{row_numbers}"
            f"+(1-{matches})*{NOT_FOUND_ROW},{position})))")
