"""Builds the blank sheet from code (Builder): every tab follows from how many profiles the sheet
holds and which slots and lines its catalog lists, so a bigger sheet is the same code with other
numbers. The formulas are in sheet_formulas.py, the look in sheet_look.py, the names and places in
sheet_schema.py.
"""
from __future__ import annotations

from collections.abc import Sequence

from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

from wwm_planner.adapters import sheet_texts as texts
from wwm_planner.adapters.sheet_formulas import (
    References,
    absolute,
    build_status,
    column,
    difference_formula,
    joined_differences,
    nth_match,
    profile_name_formula,
    steps_column,
)
from wwm_planner.adapters.sheet_layout import BASE_LINE_ORDER, SheetLayout
from wwm_planner.adapters.sheet_look import (
    CALCULATED,
    CALCULATED_HEADER,
    COLUMN_WIDTHS,
    DATE,
    FIRST_TO_FILL,
    HEADER,
    PLAIN,
    TAB_COLORS,
    TITLE,
    WRAPPED,
    TabWriter,
)
from wwm_planner.adapters.sheet_schema import (
    ARMOR_KIND,
    AVAILABLE_HEADER,
    BASE_KIND,
    BUILD_BLOCK_ROWS,
    BUILD_PIECE_HEADERS,
    BUILD_PIECE_ROWS,
    BUILD_STEP_COLUMNS,
    BUILD_STEP_HEADERS,
    BUILD_STEP_ROWS,
    BUILDS_TAB,
    CATALOG_LAST_ROW,
    CATALOG_LINE_COLUMN,
    CATALOG_LINE_HEADER,
    CATALOG_RELAY_COLUMN,
    CATALOG_SLOT_COLUMN,
    CATALOG_STATUS_COLUMN,
    CATALOG_TAB,
    COMPARISON_FIRST_LINE_ROW,
    COMPARISON_GUIDE_LABEL,
    COMPARISON_HEADERS,
    COMPARISON_LABELS,
    COMPARISON_PROFILE_CELL,
    COMPARISON_TAB,
    FOR_HEADER,
    GODSTAT_KIND,
    GUIDE_LINE_HEADER,
    GUIDE_TOTAL_ROW,
    GUIDES_FIRST_PROFILE_COLUMN,
    GUIDES_TAB,
    HELP_TAB,
    HISTORY_HEADERS,
    HISTORY_ROWS,
    HISTORY_TAB,
    INVENTORY_FIRST_PROFILE_COLUMN,
    INVENTORY_HEADERS_AFTER_PROFILES,
    INVENTORY_HEADERS_BEFORE_PROFILES,
    INVENTORY_TAB,
    KIND_HEADER,
    LAST_RETUNE_HEADER,
    LINE_HEADERS,
    ON_HOLD_VALUES,
    ORIGIN_ONLY_HEADER,
    ORIGIN_ONLY_NO,
    ORIGIN_ONLY_YES,
    PENDING_STATUS,
    PIECE_HEADER,
    RELAY_DROPDOWN,
    RELAY_HEADER,
    RESULT_HEADER,
    SEARCH_PREFIX,
    SLOT_HEADER,
    STATUS_HEADER,
    STATUS_VALUES,
    STEP_HEADER,
    STEP_HEADERS,
    STEP_ROWS,
    STEPS_TAB,
    SUMMARY_FIRST_PROFILE_ROW,
    SUMMARY_HEADER_ROW,
    SUMMARY_HEADERS,
    SUMMARY_ON_HOLD_COLUMN,
    SUMMARY_PATH_COLUMN,
    SUMMARY_TAB,
    TAB_ORDER,
    WEAPON_KIND,
    column_of,
)
from wwm_planner.adapters.sheet_version import SHEET_VERSION_CELL, version_label
from wwm_planner.domain.lines import LINES_PER_BUILD, ORIGIN_ONLY_BASE_LINES, PATHS
from wwm_planner.domain.slots import ARMOR_SLOTS, PIECES_PER_BUILD

# The game's wait between two retunes of one piece (SKILL.md, «Retuneo»).
DAYS_BETWEEN_RETUNES = 3
# The blank template: every default of SheetLayout.
TEMPLATE_LAYOUT = SheetLayout()


def dropdown(sheet: Worksheet, catalog_column: int, count: int, area: str) -> None:
    """A dropdown with the values of one Catalog list (header in row 1)."""
    validation = DataValidation(type="list",
                                formula1=absolute(CATALOG_TAB, catalog_column, 2, catalog_column,
                                                  1 + count),
                                allow_blank=True)
    validation.sqref = area
    sheet.add_data_validation(validation)


# --- Tabs -----------------------------------------------------------------------------------

def build_workbook(layout: SheetLayout = TEMPLATE_LAYOUT) -> Workbook:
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
    tab.row_of(SUMMARY_HEADER_ROW, 1, SUMMARY_HEADERS, HEADER)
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
        tab.calc(row, 5, joined_differences(references, profile, extra=True))
        tab.calc(row, 6, joined_differences(references, profile, extra=False))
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
                     difference_formula(references, f"{letter}${header_row}", f"$A{row}"),
                     array=True)
    tab.guard()


def _builds(sheet: Worksheet, references: References) -> None:
    tab = TabWriter(sheet)
    count = references.layout.profile_count
    profiles = references.summary_profiles
    block_offset = BUILD_BLOCK_ROWS - 1
    for block in range(count):
        title_row = 1 + block * BUILD_BLOCK_ROWS
        profile = f"$A${title_row}"
        tab.write(title_row, 1, f'=IF(INDEX({profiles},(ROW()+{block_offset})/{BUILD_BLOCK_ROWS})'
                                f'="","",INDEX({profiles},(ROW()+{block_offset})/'
                                f'{BUILD_BLOCK_ROWS}))', CALCULATED_HEADER)
        tab.write(title_row, 2, build_status(references, title_row), CALCULATED_HEADER)
        tab.row_of(title_row + 1, 1, BUILD_PIECE_HEADERS, CALCULATED_HEADER)
        boxes = f"({references.boxes_of(profile)}=TRUE)"
        row_numbers = f"(ROW({references.inventory_column(1)})-1)"
        for piece in range(1, BUILD_PIECE_ROWS + 1):
            for offset, header in enumerate(BUILD_PIECE_HEADERS):
                value = nth_match(references.inventory_column_under(header), boxes, row_numbers,
                                  piece)
                tab.write(title_row + 1 + piece, 1 + offset,
                          f'=IF({profile}="","",IFERROR({value}&"",""))', CALCULATED)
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


def _build_steps(tab: TabWriter, profile: str, header_row: int) -> None:
    builds = steps_column(FOR_HEADER)
    matches = (f'(({steps_column(STATUS_HEADER)}="{PENDING_STATUS}")*ISNUMBER(SEARCH(", "&{profile}'
               f'&",",", "&{builds}&",")))')
    row_numbers = f"(ROW({builds})-1)"
    for step in range(1, BUILD_STEP_ROWS + 1):
        for offset, (_, source) in enumerate(BUILD_STEP_COLUMNS):
            empty = texts.NO_PENDING_STEPS if step == 1 and offset == 0 else ""
            value = nth_match(steps_column(source), matches, row_numbers, step)
            tab.write(header_row + step, 1 + offset,
                      f'=IF({profile}="","",IFERROR({value}&"","{empty}"))', CALCULATED)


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
    slot = column(column_of(INVENTORY_HEADERS_BEFORE_PROFILES, SLOT_HEADER))
    dropdown(sheet, CATALOG_SLOT_COLUMN, len(layout.slots), f"{slot}2:{slot}{last}")
    first_line = column(column_of(INVENTORY_HEADERS_BEFORE_PROFILES, LINE_HEADERS[0]))
    last_line = column(column_of(INVENTORY_HEADERS_BEFORE_PROFILES, LINE_HEADERS[-1]))
    dropdown(sheet, CATALOG_LINE_COLUMN, len(layout.lines), f"{first_line}2:{last_line}{last}")
    relay = column(column_of(INVENTORY_HEADERS_BEFORE_PROFILES, RELAY_HEADER))
    dropdown(sheet, CATALOG_RELAY_COLUMN, len(RELAY_DROPDOWN), f"{relay}2:{relay}{last}")
    tab.guard()


def _steps(sheet: Worksheet) -> None:
    tab = TabWriter(sheet)
    tab.row_of(1, 1, STEP_HEADERS, HEADER)
    last = 1 + STEP_ROWS
    status, available, piece, last_retune, step = (
        column(column_of(STEP_HEADERS, header)) for header in (
            STATUS_HEADER, AVAILABLE_HEADER, PIECE_HEADER, LAST_RETUNE_HEADER, STEP_HEADER))
    for row in range(2, last + 1):
        date = f"{last_retune}{row}+{DAYS_BETWEEN_RETUNES}"
        tab.calc(row, column_of(STEP_HEADERS, AVAILABLE_HEADER),
                 f'=IF({step}{row}="","",IF(LEFT({piece}{row},{len(SEARCH_PREFIX)})='
                 f'"{SEARCH_PREFIX}","—",IF({status}{row}<>"{PENDING_STATUS}","",'
                 f'IF({last_retune}{row}="","Available now",IF(TODAY()>={date},"Available now",'
                 f'"From "&YEAR({date})&"-"&TEXT(MONTH({date}),"00")&"-"&TEXT(DAY({date}),"00"))))))')
    _style_step_columns(tab, STEP_HEADERS, last)
    dropdown(sheet, CATALOG_STATUS_COLUMN, len(STATUS_VALUES), f"{status}2:{status}{last}")
    tab.guard([f"{available}2:{available}{last}"])


def _style_step_columns(tab: TabWriter, headers: Sequence[str], last_row: int) -> None:
    """The columns Steps and History share: from the piece to the result, long texts; then a date."""
    tab.style_area(2, last_row, column_of(headers, PIECE_HEADER), column_of(headers, RESULT_HEADER),
                   WRAPPED)
    date = column_of(headers, LAST_RETUNE_HEADER)
    tab.style_area(2, last_row, date, date, DATE)


def _history(sheet: Worksheet) -> None:
    tab = TabWriter(sheet)
    tab.row_of(1, 1, HISTORY_HEADERS, HEADER)
    _style_step_columns(tab, HISTORY_HEADERS, 1 + HISTORY_ROWS)


def _comparison(sheet: Worksheet, references: References) -> None:
    layout, tab = references.layout, TabWriter(sheet)
    first, last = COMPARISON_FIRST_LINE_ROW, COMPARISON_FIRST_LINE_ROW + len(layout.guide_rows) - 1
    tab.write(1, 1, COMPARISON_LABELS[0], PLAIN)
    tab.write(*COMPARISON_PROFILE_CELL, layout.profiles[0], FIRST_TO_FILL)
    tab.write(1, 3, COMPARISON_GUIDE_LABEL, PLAIN)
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
