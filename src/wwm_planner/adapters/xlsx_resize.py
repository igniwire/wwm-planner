"""Resizes a player's sheet (python -m wwm_planner --resize): builds the sheet again from code
with the profile slots asked for and the weapons and godstats of its Catalog tab, then copies
the player's data into it.

Nothing is lost without a word. A cell the player wrote goes to its place in the new sheet, or
the resize stops and names it: a profile that does not fit, a guide count for a line the
Catalog no longer lists, a value outside the cells the sheet keeps. Text the template owns
(headers, help) comes from the current template; where the player's copy said something else,
the result lists it. Formulas are never copied: the new sheet has its own, which need a
recalculation before the sheet can be read. A formula the player wrote stops the resize too,
except the =TRUE() and =FALSE() LibreOffice saves the boxes as.

A sheet made before the Path column (0.1.6) counted Formless in Guides rows that are gone: their
counts move to the Max or Min of each build's path, which the player says first (Summary column I
of the old sheet); without it the resize stops and asks.

A sheet that went through another spreadsheet program can come back with its tabs changed, as a
player's did (2026-12-30): History renamed, and a hidden tab with a copy of the dropdowns' options.
Both are undone before anything is compared (_undo_export_changes).
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import Any

from openpyxl.cell import Cell
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.worksheet.worksheet import Worksheet

from wwm_planner.adapters.sheet_layout import SheetLayout, example_profiles
from wwm_planner.adapters.sheet_schema import (
    CATALOG_TAB,
    COMPARISON_PROFILE_CELL,
    COMPARISON_TAB,
    GUIDE_ROWS_AFTER_GODSTATS,
    GUIDE_ROWS_BEFORE_GODSTATS,
    GUIDE_TOTAL_ROW,
    GUIDES_FIRST_PROFILE_COLUMN,
    GUIDES_TAB,
    HISTORY_TAB,
    INVENTORY_FIRST_PROFILE_COLUMN,
    INVENTORY_HEADERS_AFTER_PROFILES,
    INVENTORY_TAB,
    ON_HOLD_VALUES,
    ORIGIN_ONLY_HEADER,
    PATH_HEADER,
    STEPS_TAB,
    SUMMARY_FIRST_PROFILE_ROW,
    SUMMARY_HEADER_ROW,
    SUMMARY_ON_HOLD_COLUMN,
    SUMMARY_PATH_COLUMN,
    SUMMARY_TAB,
    TAB_ORDER,
)
from wwm_planner.adapters.sheet_version import SHEET_VERSION_CELL, read_version
from wwm_planner.adapters.xlsx_repository import OLD_FORMLESS_ROWS, open_workbook, read_catalog_lists, read_path
from wwm_planner.adapters.xlsx_template import build_workbook
from wwm_planner.domain.catalog import DEFAULT_GODSTATS, DEFAULT_WEAPONS
from wwm_planner.domain.errors import DataError, any_of
from wwm_planner.domain.lines import PATHS

# The hidden tab of sheets made before the Catalog tab: its lists are the template's.
OLD_DROPDOWN_TAB = "Dropdown options"
# What History comes back as from a program that does not allow that name (Excel reserves it).
RENAMED_HISTORY_TAB = "History_"
# The Guides rows before the godstats in a sheet made before the Path column (0.1.6).
OLD_ROWS_BEFORE_GODSTATS = (
    "Max Phys", "Power", "Crit", "Agility", "Precision", "Min Phys", "Momentum", "Affinity",
    "Max Formless / Max Stonesplit", "Max Silkbind", "Min Silkbind", "Max Bellstrike", "Min Bellstrike",
    "Max Bamboocut", "Min Stonesplit", "Min Bamboocut", "Min Formless")
BOX_FORMULAS = {"=TRUE()": True, "=FALSE()": False}
# How many cells a "would be lost" message names before "and N more".
CELLS_NAMED = 10

Position = tuple[int, int]     # (row, column), 1-based


@dataclass(frozen=True)
class ResizeResult:
    """profile_slots: the new sheet's slots. profiles: the names kept, in priority order.
    replaced_texts: cells of template text the player's copy had different (sheet!cell).
    left_out_tabs: hidden tabs that only held copies of the dropdowns' options."""

    profile_slots: int
    profiles: tuple[str, ...]
    weapons: tuple[str, ...]
    godstats: tuple[str, ...]
    replaced_texts: tuple[str, ...]
    left_out_tabs: tuple[str, ...] = ()

    def summary(self, destination: str) -> str:
        lines = [f"Wrote {destination}: {self.profile_slots} profile slots, "
                 f"{len(self.profiles)} profiles ({', '.join(self.profiles)}), "
                 f"{len(self.weapons)} weapons, {len(self.godstats)} godstats.",
                 "Recalculate it (LibreOffice, or open and save it in Excel) before reading it."]
        if self.replaced_texts:
            lines.append("Template text replaced with the current template's: "
                         + ", ".join(self.replaced_texts))
        if self.left_out_tabs:
            lines.append(f"Hidden tab left out: {', '.join(self.left_out_tabs)} (it only held the "
                         f"options of the dropdowns, which the new sheet has)")
        return "\n".join(lines)


class _Mapping:
    """Where each cell the player can write in the old sheet goes in the new one."""

    def __init__(self, old: SheetLayout, new: SheetLayout, paths: Mapping[int, str]) -> None:
        """paths: old profile slot -> the path its build selected, where it has one."""
        self.old, self.new, self.paths = old, new, paths
        self.extra_profiles = new.profile_count - old.profile_count
        self.extra_guide_rows = len(new.guide_rows) - len(old.guide_rows)
        self.new_guide_row = {line: 2 + index for index, line in enumerate(new.guide_rows)}
        self.by_tab: dict[str, Callable[[int, int], Position | None]] = {
            SUMMARY_TAB: self._summary, COMPARISON_TAB: self._comparison,
            INVENTORY_TAB: self._inventory, GUIDES_TAB: self._guides}

    def target(self, tab: str, row: int, column: int) -> Position | None:
        """The new place of a player's cell, or None when the cell is not the player's."""
        if tab in self.by_tab:
            return self.by_tab[tab](row, column)
        if tab in (STEPS_TAB, HISTORY_TAB):
            return (row, column) if row > 1 else None   # every row below the headers
        return None                                     # Builds, help: nothing of the player's

    def always_copied(self, tab: str, row: int, column: int) -> bool:
        """Cells the template fills with a value the player replaces: example profile names,
        the compared profile, the profile boxes."""
        if tab == SUMMARY_TAB:
            return column == 1 and self._old_profile(row - SUMMARY_FIRST_PROFILE_ROW)
        if tab == COMPARISON_TAB:
            return (row, column) == COMPARISON_PROFILE_CELL
        return tab == INVENTORY_TAB and row > 1 and self._old_profile(
            column - INVENTORY_FIRST_PROFILE_COLUMN)

    def _old_profile(self, index: int) -> bool:
        return 0 <= index < self.old.profile_count

    def _profile_index(self, index: int) -> int | None:
        """A profile slot of the old sheet that the new one has."""
        return index if self._old_profile(index) and index < self.new.profile_count else None

    def _summary(self, row: int, column: int) -> Position | None:
        index = self._profile_index(row - SUMMARY_FIRST_PROFILE_ROW)
        players = column in (1, SUMMARY_ON_HOLD_COLUMN, SUMMARY_PATH_COLUMN)
        return (row, column) if players and index is not None else None

    def _comparison(self, row: int, column: int) -> Position | None:
        return COMPARISON_PROFILE_CELL if (row, column) == COMPARISON_PROFILE_CELL else None

    def _inventory(self, row: int, column: int) -> Position | None:
        first, old_last = (INVENTORY_FIRST_PROFILE_COLUMN,
                           INVENTORY_FIRST_PROFILE_COLUMN + self.old.profile_count - 1)
        if row == 1:
            template_headers_end = old_last + len(INVENTORY_HEADERS_AFTER_PROFILES)
            return (row, column + self.extra_profiles) if column > template_headers_end else None
        if column < first:
            return row, column
        if column > old_last:
            return row, column + self.extra_profiles
        index = self._profile_index(column - first)
        return (row, first + index) if index is not None else None

    def _guides(self, row: int, column: int) -> Position | None:
        """A guide count follows its line's row; a note follows its row, or the rows below the
        Total row; every column after the profiles moves with them."""
        total_row = 2 + len(self.old.guide_rows)
        if row == 1 or row == total_row:
            return None
        new_column = self._guides_column(column)
        if row > total_row:
            return (row + self.extra_guide_rows, new_column) if new_column else None
        line = self._line_today(self.old.guide_rows[row - 2], column - GUIDES_FIRST_PROFILE_COLUMN)
        new_row = self.new_guide_row.get(line)
        return (new_row, new_column) if new_row and new_column and column != 1 else None

    def _line_today(self, line: str, profile_index: int) -> str:
        """The new sheet's row for an old one: an old Formless row is the Max or Min of the build's
        path (a build with no path and a count there was already stopped)."""
        path = self.paths.get(profile_index)
        return f"{OLD_FORMLESS_ROWS[line]} {path}" if line in OLD_FORMLESS_ROWS and path else line

    def _guides_column(self, column: int) -> int | None:
        first = GUIDES_FIRST_PROFILE_COLUMN
        if column < first:
            return column
        if column >= first + self.old.profile_count:
            return column + self.extra_profiles
        index = self._profile_index(column - first)
        return first + index if index is not None else None


def resize_sheet(source: str, destination: str, profile_slots: int | None = None) -> ResizeResult:
    """Write to destination the source sheet rebuilt with profile_slots slots (default: as
    many as it has) and the weapons and godstats of its Catalog tab."""
    if Path(source).resolve() == Path(destination).resolve():
        raise DataError("Write the resized sheet to a new file, not over the sheet being read")
    workbook = open_workbook(source, computed_values=False)
    left_out = _undo_export_changes(workbook)
    _stop_on_unknown_tabs(workbook)
    has_catalog = CATALOG_TAB in workbook.sheetnames
    weapons, godstats = (read_catalog_lists(workbook[CATALOG_TAB]) if has_catalog
                         else (DEFAULT_WEAPONS, None))
    old = _old_layout(workbook, weapons)
    if godstats is None:
        # A sheet made before the Catalog tab gets the template's godstats, and keeps any
        # Guides row the player added by hand.
        godstats = DEFAULT_GODSTATS + tuple(name for name in old.godstats
                                             if name not in DEFAULT_GODSTATS)
    slots = old.profile_count if profile_slots is None else profile_slots
    if slots < 1:
        raise DataError(f"A sheet needs at least 1 profile slot (asked for {slots})")
    names = _profile_names(workbook[SUMMARY_TAB], old)
    if len(names) > slots:
        raise DataError(f"{slots} profile slots cannot hold the {len(names)} profiles of the "
                        f"sheet ({', '.join(names)}): ask for at least {len(names)}")
    paths = _paths(workbook, old)
    new = SheetLayout(example_profiles(slots), weapons, godstats)
    try:
        old_blank, rebuilt = build_workbook(old), build_workbook(new)
    except ValueError as error:
        raise DataError(f"The sheet cannot be rebuilt: {error}") from None
    replaced = _copy_player_cells(workbook, old_blank, rebuilt, _Mapping(old, new, paths))
    rebuilt.properties = workbook.properties
    rebuilt.save(destination)
    return ResizeResult(slots, tuple(names), weapons, godstats, tuple(replaced), left_out)


def _undo_export_changes(workbook: Workbook) -> tuple[str, ...]:
    """Give History its name back and take out the hidden tabs that only copy the dropdowns'
    options; return the names of those tabs. The program names them in the player's language, so
    they are known by what they hold: any other text in one, and it stays (and stops the resize)."""
    if RENAMED_HISTORY_TAB in workbook.sheetnames and HISTORY_TAB not in workbook.sheetnames:
        workbook[RENAMED_HISTORY_TAB].title = HISTORY_TAB
    if CATALOG_TAB not in workbook.sheetnames:
        return ()
    options = {*_values(workbook[CATALOG_TAB]), *ON_HOLD_VALUES, *PATHS}
    copies = [tab for tab in workbook.worksheets
              if tab.title not in TAB_ORDER and tab.sheet_state != Worksheet.SHEETSTATE_VISIBLE
              and _values(tab) and _values(tab) <= options]
    for tab in copies:
        workbook.remove(tab)
    return tuple(tab.title for tab in copies)


def _values(tab: Worksheet) -> set[Any]:
    return {value for row in tab.iter_rows(values_only=True) for value in row if value is not None}


def _stop_on_unknown_tabs(workbook: Workbook) -> None:
    known = set(TAB_ORDER) | ({OLD_DROPDOWN_TAB} if CATALOG_TAB not in workbook.sheetnames
                              else set())
    missing = [tab for tab in TAB_ORDER if tab != CATALOG_TAB and tab not in workbook.sheetnames]
    if missing:
        raise DataError(f"The sheet has no {', '.join(missing)} tab: it is not the template")
    unknown = [tab for tab in workbook.sheetnames if tab not in known]
    if unknown:
        raise DataError(f"The template has no {', '.join(unknown)} tab: move what it holds to "
                        f"Notes, or keep a copy of the sheet, then remove the tab and resize")


def _old_layout(workbook: Workbook, weapons: tuple[str, ...]) -> SheetLayout:
    """The layout the sheet was built with: its profile slots (from the Guides header) and its
    Guides rows (a godstat added to the Catalog has no row until the sheet is resized)."""
    guides = workbook[GUIDES_TAB]
    header = [cell.value for cell in guides[1]]
    if ORIGIN_ONLY_HEADER not in header:
        raise DataError(f"The {GUIDES_TAB} tab has no '{ORIGIN_ONLY_HEADER}' header: the sheet "
                        f"is not the template, or was changed by hand")
    slots = header.index(ORIGIN_ONLY_HEADER) + 1 - GUIDES_FIRST_PROFILE_COLUMN
    rows = []
    for row in range(2, guides.max_row + 1):
        name = guides.cell(row, 1).value
        if name == GUIDE_TOTAL_ROW:
            break
        rows.append(name)
    before, after = len(GUIDE_ROWS_BEFORE_GODSTATS), len(GUIDE_ROWS_AFTER_GODSTATS)
    first_rows = GUIDE_ROWS_BEFORE_GODSTATS
    if tuple(rows[:len(OLD_ROWS_BEFORE_GODSTATS)]) == OLD_ROWS_BEFORE_GODSTATS:
        first_rows, before = OLD_ROWS_BEFORE_GODSTATS, len(OLD_ROWS_BEFORE_GODSTATS)
    if (tuple(rows[:before]) != first_rows
            or tuple(rows[len(rows) - after:]) != GUIDE_ROWS_AFTER_GODSTATS):
        raise DataError(f"The {GUIDES_TAB} rows are not the template's (changed by hand?): "
                        f"they must start with {GUIDE_ROWS_BEFORE_GODSTATS[0]} and end with "
                        f"{GUIDE_ROWS_AFTER_GODSTATS[-1]}, with the godstats between them")
    return SheetLayout(example_profiles(slots), weapons, tuple(rows[before:len(rows) - after]),
                       first_rows)


def _profile_names(summary: Worksheet, old: SheetLayout) -> list[str]:
    values = [summary.cell(SUMMARY_FIRST_PROFILE_ROW + index, 1).value
              for index in range(old.profile_count)]
    return [str(value).strip() for value in values if value is not None and str(value).strip()]


def _paths(workbook: Workbook, old: SheetLayout) -> dict[int, str]:
    """Profile slot -> the path written in Summary. Stops when an old Formless row has a count for
    a build with no path: only the player knows which path it was for."""
    summary, guides = workbook[SUMMARY_TAB], workbook[GUIDES_TAB]
    paths: dict[int, str] = {}
    asking = []
    for index in range(old.profile_count):
        row = SUMMARY_FIRST_PROFILE_ROW + index
        name = str(summary.cell(row, 1).value or "").strip()
        path = read_path(name, summary.cell(row, SUMMARY_PATH_COLUMN).value)
        if path:
            paths[index] = path
        elif any(guides.cell(2 + position, GUIDES_FIRST_PROFILE_COLUMN + index).value
                 for position, line in enumerate(old.guide_rows) if line in OLD_FORMLESS_ROWS):
            asking.append(name)
    if asking:
        header = summary.cell(SUMMARY_HEADER_ROW, SUMMARY_PATH_COLUMN).coordinate
        raise DataError(f"Formless now counts as the path of each build, and the sheet does not say "
                        f"the path of {', '.join(asking)}. Ask the player which one each uses "
                        f"({any_of(PATHS)}), write '{PATH_HEADER}' in Summary "
                        f"{header} and each path below it, in the row of its profile, then resize")
    return paths


def _is_formula(value: Any) -> bool:
    return isinstance(value, ArrayFormula) or (isinstance(value, str) and value.startswith("="))


def _written_value(value: Any) -> Any:
    """What the player wrote. LibreOffice saves a ticked box as the formula =TRUE()."""
    return BOX_FORMULAS.get(value, value) if isinstance(value, str) else value


class _Fate(Enum):
    """What the resize does with a cell that has something in it."""

    KEPT_BY_TEMPLATE = auto()   # the new sheet already has it, or its own version of it
    COPIED = auto()             # the player's, with a place in the new sheet
    REPLACED = auto()           # template text the player's copy had different: listed
    LOST = auto()               # the player's, with no place: stops the resize


def _fate(tab: str, cell: Cell, value: Any, template_value: Any, mapping: _Mapping) -> _Fate:
    if (tab, (cell.row, cell.column)) == (SUMMARY_TAB, SHEET_VERSION_CELL) and read_version(value):
        return _Fate.KEPT_BY_TEMPLATE
    if _is_formula(value):
        # The template's formulas are rebuilt; one the player wrote has no copy.
        players = tab != CATALOG_TAB and not _is_formula(template_value)
        return _Fate.LOST if players else _Fate.KEPT_BY_TEMPLATE
    if template_value is not None and not mapping.always_copied(tab, cell.row, cell.column):
        if value == template_value:
            return _Fate.KEPT_BY_TEMPLATE
        return _Fate.LOST if _is_formula(template_value) else _Fate.REPLACED
    has_a_place = mapping.target(tab, cell.row, cell.column) is not None
    return _Fate.COPIED if has_a_place else _Fate.LOST


def _copy_player_cells(workbook: Workbook, old_blank: Workbook, rebuilt: Workbook,
                       mapping: _Mapping) -> list[str]:
    """Copy every cell the player wrote; return the template texts replaced. Stops, before
    anything is written, when a cell would be lost."""
    writes: list[tuple[str, Position, Any]] = []
    places: dict[_Fate, list[str]] = {fate: [] for fate in _Fate}
    for tab, cell, value in _filled_cells(workbook):
        # The Catalog tab is rebuilt from its own lists: compare it with the rebuilt one.
        blank = (rebuilt if tab == CATALOG_TAB else old_blank)[tab]
        fate = _fate(tab, cell, value, blank.cell(cell.row, cell.column).value, mapping)
        places[fate].append(f"{tab}!{cell.coordinate}")
        if fate is _Fate.COPIED:
            writes.append((tab, mapping.target(tab, cell.row, cell.column), value))
    _stop_on_lost_cells(places[_Fate.LOST])
    _clear_filled_in_names(rebuilt, mapping.new)
    _write_cells(rebuilt, writes)
    return places[_Fate.REPLACED]


def _filled_cells(workbook: Workbook) -> Iterator[tuple[str, Cell, Any]]:
    """(tab, cell, what is written in it) for every cell that is not empty. An unticked box is the
    same as an empty one."""
    for sheet in workbook.worksheets:
        if sheet.title == OLD_DROPDOWN_TAB:
            continue
        for row in sheet.iter_rows():
            for cell in row:
                value = _written_value(cell.value)
                if value is not None and value is not False:
                    yield sheet.title, cell, value


def _stop_on_lost_cells(lost: list[str]) -> None:
    if lost:
        more = f" and {len(lost) - CELLS_NAMED} more" if len(lost) > CELLS_NAMED else ""
        raise DataError(f"These cells have no place in the resized sheet and would be lost: "
                        f"{', '.join(lost[:CELLS_NAMED])}{more}. Move what they hold (to Notes, "
                        f"or to a profile slot the new sheet has), or ask for more profile "
                        f"slots, then resize")


def _write_cells(rebuilt: Workbook, writes: Iterable[tuple[str, Position, Any]]) -> None:
    """Two old Guides rows that are one now (Formless and its path's own line) add up."""
    written: set[tuple[str, Position]] = set()
    for tab, place, value in writes:
        cell = rebuilt[tab].cell(*place)
        if (tab, place) in written:
            if not all(isinstance(count, (int, float)) for count in (cell.value, value)):
                raise DataError(f"{tab}!{cell.coordinate} of the resized sheet adds two counts of "
                                f"the old one, '{cell.value}' and '{value}': write both as numbers")
            value += cell.value
        cell.value = value
        written.add((tab, place))


def _clear_filled_in_names(rebuilt: Workbook, layout: SheetLayout) -> None:
    """The example names go: the player's names (or blanks) take their place."""
    for index in range(layout.profile_count):
        rebuilt[SUMMARY_TAB].cell(SUMMARY_FIRST_PROFILE_ROW + index, 1).value = None
    rebuilt[COMPARISON_TAB].cell(*COMPARISON_PROFILE_CELL).value = None
