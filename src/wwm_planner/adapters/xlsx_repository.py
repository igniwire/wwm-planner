"""Reads the build sheet exported as .xlsx (Repository + Adapter).

The sheet is the English template (template/wwm-planner-sheet.xlsx), which Claude fills from
whatever the player brings; its tab names, headers and values are mapped to the domain only here.

Tabs used:
- Summary: the sheet's version (A2, sheet_version.py), the profiles in priority order (column
  "Profile"), optionally which ones are on hold
  (column "On hold") and the path each build selected (column "Path"), and, for the oracle test, the changes, extra and missing lines the sheet
  computes.
- Inventory: one row per piece. Columns by header: Piece, Slot, Relay, Line 1..5, Line R, one
  checkbox column per profile and, optionally, "Excluded in R" (what already rolled on the R
  line, comma-separated; "none" when nothing else did; empty or "?" when the history is
  incomplete).
- Guides: one row per line type and one column per profile, down to the "Total" row.
- Catalog (optional): Slot and Kind (Armor or Weapon), Line and Kind (Base or Godstat). The
  armor slots and the base lines must be exactly the game's; the weapons and godstats are the
  sheet's. A sheet without it has the template's lists (DEFAULT_CATALOG).
"""
from __future__ import annotations

import re
import zipfile
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import cached_property
from types import MappingProxyType
from typing import Any

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from wwm_planner.adapters.repository import InventoryRepository
from wwm_planner.adapters.sheet_version import SHEET_VERSION_CELL, version_notice, version_status
from wwm_planner.domain.catalog import DEFAULT_CATALOG, Catalog
from wwm_planner.domain.errors import DataError, any_of
from wwm_planner.domain.inventory import Inventory
from wwm_planner.domain.lines import BASE_LINES, LINES_PER_PIECE, PATHS
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile
from wwm_planner.domain.slots import ARMOR_SLOTS
from wwm_planner.domain.validation import why_path_is_needed


# The template's tab names, headers and values (mapped to the domain only in this module).
SUMMARY_TAB, INVENTORY_TAB, GUIDES_TAB = "Summary", "Inventory", "Guides"
PROFILE_HEADER = "Profile"
CHANGES_HEADER, EXTRA_HEADER, MISSING_HEADER = "Changes today", "Extra", "Missing"
ON_HOLD_HEADER, PATH_HEADER = "On hold", "Path"
PIECE_HEADER, SLOT_HEADER, RELAY_HEADER = "Piece", "Slot", "Relay"
LINE_HEADERS: tuple[str, ...] = tuple(f"Line {number}" for number in range(1, LINES_PER_PIECE + 1))
RETUNED_LINE_HEADER = "Line R"
EXCLUDED_OUTCOMES_HEADER = "Excluded in R"
REQUIRED_INVENTORY_HEADERS: tuple[str, ...] = (
    PIECE_HEADER, SLOT_HEADER, RELAY_HEADER, *LINE_HEADERS, RETUNED_LINE_HEADER)
GUIDE_TOTAL_ROW = "Total"
RELAYED_VALUE = "Yes"
# Every value the Relay dropdown offers; any other value stops the reading, because a relayed
# piece read as not relayed would get retunes the game refuses.
RELAY_VALUES: tuple[str, ...] = ("Yes", "No", "Origin")
ON_HOLD_VALUE = "Yes"
# Every value the On hold dropdown offers; empty is "No", and any other value stops the reading.
ON_HOLD_VALUES: tuple[str, ...] = (ON_HOLD_VALUE, "No")

# Guides rows of the sheets made before the Path column (0.1.6), which counted Formless without
# knowing each build's path -> the kind of line they held. --resize moves their counts.
OLD_FORMLESS_ROWS: Mapping[str, str] = MappingProxyType(
    {"Max Formless / Max Stonesplit": "Max", "Min Formless": "Min"})

# The Catalog tab: the slots and the lines the sheet knows, each with its kind. The armor slots
# and the base lines are fixed by the game; the weapons and the godstats grow with patches.
CATALOG_TAB = "Catalog"
CATALOG_LINE_HEADER, KIND_HEADER = "Line", "Kind"
ARMOR_KIND, WEAPON_KIND = "Armor", "Weapon"
BASE_KIND, GODSTAT_KIND = "Base", "Godstat"

# What openpyxl raises on a file that is not a workbook: another extension, not a zip, a zip
# without Office parts (KeyError), another Office document (OSError).
NOT_A_SPREADSHEET_ERRORS = (InvalidFileException, zipfile.BadZipFile, KeyError, OSError)

# The tab that tells the old Spanish sheet, which is no longer read.
OLD_SPANISH_SUMMARY_TAB = "Resumen"

# In "Excluded in R": the history is incomplete, or it is complete and nothing else rolled.
UNKNOWN_HISTORY_MARK = "?"
NOTHING_EXCLUDED_MARK = "none"

# The summary header row is searched for in the first rows of the tab.
HEADER_SEARCH_ROWS = 20
HEADER_ROW = 1
FIRST_DATA_ROW = 2



@dataclass(frozen=True)
class SummaryRow:
    """What the sheet's summary tab computes for one profile (None when the column is absent),
    and what the player wrote there: whether the build is on hold, and its path."""

    changes: int | None
    extra: Mapping[str, int] | None
    missing: Mapping[str, int] | None
    on_hold: bool = False
    path: str | None = None


def parse_counts(text: Any, tab_name: str) -> dict[str, int]:
    """'1 Min Phys, 2 Power' -> {'Min Phys': 1, 'Power': 2}. tab_name goes in the error."""
    if not text:
        return {}
    counts = {}
    for part in str(text).split(","):
        match = re.match(r"\s*(\d+)\s+(.+?)\s*$", part)
        if not match:
            raise DataError(f"Cannot read '{part.strip()}' in the {tab_name} tab "
                            f"(expected a count and a line, e.g. '2 Power')")
        counts[match.group(2)] = int(match.group(1))
    return counts


class XlsxRepository(InventoryRepository):
    def __init__(self, path: str) -> None:
        self._path = path

    def load(self) -> Inventory:
        rows = self._summary_rows
        names = list(rows)
        guides = self._guides(names)
        pieces, equipped = self._inventory(names)
        profiles = tuple(Profile(name, guides[name], tuple(equipped[name]),
                                 rows[name].on_hold, rows[name].path) for name in names)
        _stop_on_missing_paths(profiles, pieces)
        return Inventory(pieces, profiles, self._catalog)

    def summary(self) -> Mapping[str, SummaryRow]:
        """Profile name -> its row of the summary tab; used by the oracle test."""
        return MappingProxyType(self._summary_rows)

    def version_notice(self) -> str | None:
        """What to tell the player when the template changed after this sheet was made."""
        return version_notice(self._version_cell)

    def version_status(self) -> str:
        """Both versions and whether the sheet needs an update; the sheet may be not recalculated."""
        return version_status(self._version_cell)

    @property
    def _version_cell(self) -> Any:
        return self._tab(SUMMARY_TAB).cell(*SHEET_VERSION_CELL).value

    @cached_property
    def _workbook(self) -> Workbook:
        return open_workbook(self._path, computed_values=True)

    def _tab(self, name: str) -> Worksheet:
        sheetnames = self._workbook.sheetnames
        if (name == SUMMARY_TAB and name not in sheetnames
                and OLD_SPANISH_SUMMARY_TAB in sheetnames):
            raise DataError(f"This is the old Spanish sheet (it has a {OLD_SPANISH_SUMMARY_TAB} tab): "
                            f"the optimizer reads only the English template. Copy the data into "
                            f"template/wwm-planner-sheet.xlsx first, then check it")
        if name not in sheetnames:
            raise DataError(f"The sheet has no {name} tab")
        return self._workbook[name]

    # --- Catalog --------------------------------------------------------------------------

    @cached_property
    def _catalog(self) -> Catalog:
        """The weapons and godstats the sheet lists. A sheet made before the Catalog tab has the
        lists of the template it was made with."""
        if CATALOG_TAB not in self._workbook.sheetnames:
            return DEFAULT_CATALOG
        weapons, godstats = read_catalog_lists(self._tab(CATALOG_TAB))
        return Catalog(frozenset(weapons), frozenset(godstats))

    # --- Summary --------------------------------------------------------------------------

    @cached_property
    def _summary_rows(self) -> dict[str, SummaryRow]:
        """Read once: load() takes the profile names and which are on hold, summary() the
        computed values."""
        tab = self._tab(SUMMARY_TAB)
        header_row = _find_header_row(tab, PROFILE_HEADER)
        headers = _headers(tab, header_row)
        rows = {}
        row = header_row + 1
        while tab.cell(row, 1).value:
            name = str(tab.cell(row, 1).value).strip()
            if name in rows:
                raise DataError(f"Duplicate profile in the {SUMMARY_TAB} tab: {name}")
            rows[name] = SummaryRow(
                changes=_cell(tab, row, headers, CHANGES_HEADER),
                extra=_counts_or_none(tab, row, headers, EXTRA_HEADER),
                missing=_counts_or_none(tab, row, headers, MISSING_HEADER),
                on_hold=_on_hold(name, _cell(tab, row, headers, ON_HOLD_HEADER)),
                path=read_path(name, _cell(tab, row, headers, PATH_HEADER)))
            row += 1
        if not rows:
            raise DataError(f"The {SUMMARY_TAB} tab has no profiles")
        return rows

    # --- Guides -------------------------------------------------------------------------

    def _guides(self, profile_names: list[str]) -> dict[str, dict[str, int]]:
        """Profile name -> guide. Every profile, PvE or PvP, needs its own column with numbers:
        nothing is derived from another profile."""
        tab = self._tab(GUIDES_TAB)
        headers = _headers(tab, HEADER_ROW)
        columns = {name: column for name, column in headers.items() if column > 0}
        _stop_if_not_recalculated(GUIDES_TAB, headers, profile_names)
        counts: dict[str, dict[str, float]] = {name: {} for name in columns}
        row = FIRST_DATA_ROW
        while True:
            guide_row = tab.cell(row, 1).value
            if guide_row is None or str(guide_row).strip() == GUIDE_TOTAL_ROW:
                break
            for name, column in columns.items():
                count = tab.cell(row, column + 1).value
                if isinstance(count, (int, float)) and not isinstance(count, bool) and count:
                    counts[name][str(guide_row).strip()] = count
            row += 1
        _stop_on_columns_without_profile(
            GUIDES_TAB, [name for name, guide in counts.items() if guide], profile_names)
        _stop_on_old_formless_rows(counts, profile_names)
        guides = {name: _whole_counts(name, counts.get(name, {})) for name in profile_names}
        for name, guide in guides.items():
            if not guide:
                raise DataError(f"Could not find the guide for {name} "
                                f"in the {GUIDES_TAB} tab")
        return guides

    # --- Inventory --------------------------------------------------------------------

    def _inventory(self, profile_names: list[str]
                   ) -> tuple[dict[str, Piece], dict[str, list[str]]]:
        tab = self._tab(INVENTORY_TAB)
        headers = _headers(tab, HEADER_ROW)
        missing_headers = [h for h in REQUIRED_INVENTORY_HEADERS if h not in headers]
        if missing_headers:
            raise DataError(f"The {INVENTORY_TAB} tab is missing columns: "
                            f"{missing_headers}")
        pieces: dict[str, Piece] = {}
        equipped: dict[str, list[str]] = {name: [] for name in profile_names}
        # A checkbox cell holds True; no other inventory column does.
        checkbox_columns: set[str] = set()
        for values in tab.iter_rows(min_row=FIRST_DATA_ROW, values_only=True):
            name = values[headers[PIECE_HEADER]]
            if not name:
                continue
            name = str(name).strip()
            if name in pieces:
                raise DataError(f"Duplicate piece in the {INVENTORY_TAB} tab: {name}")
            pieces[name] = _piece(name, values, headers, self._catalog)
            checkbox_columns.update(header for header, column in headers.items()
                                    if values[column] is True)
            for profile_name in profile_names:
                if profile_name in headers and _box_is_ticked(name, profile_name,
                                                              values[headers[profile_name]]):
                    equipped[profile_name].append(name)
        _stop_on_columns_without_profile(
            INVENTORY_TAB, [h for h in headers if h in checkbox_columns], profile_names)
        return pieces, equipped


def open_workbook(path: str, computed_values: bool) -> Workbook:
    """computed_values: what each formula gives instead of the formula."""
    try:
        return openpyxl.load_workbook(path, data_only=computed_values)
    except FileNotFoundError:
        raise DataError(f"File not found: {path}") from None
    except NOT_A_SPREADSHEET_ERRORS:
        raise DataError(f"Cannot open {path} as a spreadsheet (export the sheet as .xlsx)") from None


def _text(value: Any) -> str:
    """What a cell says, without the spaces around it; an empty cell says nothing."""
    return "" if value is None else str(value).strip()


def read_catalog_lists(tab: Worksheet) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The weapons and the godstats of a Catalog tab, in sheet order, after checking that its
    armor slots and base lines are exactly the game's."""
    slots = _catalog_kinds(tab, SLOT_HEADER, (ARMOR_KIND, WEAPON_KIND))
    lines = _catalog_kinds(tab, CATALOG_LINE_HEADER, (BASE_KIND, GODSTAT_KIND))
    _stop_unless_exactly(slots, ARMOR_KIND, ARMOR_SLOTS)
    _stop_unless_exactly(lines, BASE_KIND, BASE_LINES)
    return (tuple(name for name, kind in slots.items() if kind == WEAPON_KIND),
            tuple(name for name, kind in lines.items() if kind == GODSTAT_KIND))


def _catalog_kinds(tab: Worksheet, name_header: str, kinds: tuple[str, ...]) -> dict[str, str]:
    """Name -> kind, from a name column and the Kind column right after it."""
    headers = _headers(tab, HEADER_ROW)
    if name_header not in headers:
        raise DataError(f"The {CATALOG_TAB} tab has no {name_header} column")
    name_column = headers[name_header]
    if tab.cell(HEADER_ROW, name_column + 2).value != KIND_HEADER:
        raise DataError(f"The {CATALOG_TAB} tab needs a {KIND_HEADER} column right after "
                        f"{name_header}")
    found: dict[str, str] = {}
    row = FIRST_DATA_ROW
    while (name := str(tab.cell(row, name_column + 1).value or "").strip()):
        kind = str(tab.cell(row, name_column + 2).value or "").strip()
        if name in found:
            raise DataError(f"The {CATALOG_TAB} tab lists {name} twice")
        if kind not in kinds:
            raise DataError(f"The {CATALOG_TAB} tab says {name} is '{kind}' "
                            f"(must be {' or '.join(kinds)})")
        found[name] = kind
        row += 1
    return found


def _stop_unless_exactly(found: Mapping[str, str], kind: str, fixed: Iterable[str]) -> None:
    """The game fixes these names: the sheet may not rename, drop or add any."""
    listed = {name for name, its_kind in found.items() if its_kind == kind}
    missing, extra = sorted(set(fixed) - listed), sorted(listed - set(fixed))
    if missing or extra:
        raise DataError(f"The {CATALOG_TAB} tab must list exactly the game's {kind} names: "
                        f"missing {missing}, not the game's {extra}")


def _stop_if_not_recalculated(tab_name: str, headers: Mapping[str, int],
                              profile_names: list[str]) -> None:
    """The profile names in the Guides header are formulas: a sheet saved by openpyxl without
    recalculating it has no value in them, and every guide would look missing."""
    if not any(name in headers for name in profile_names):
        raise DataError(f"The {tab_name} tab has no profile names in its header row: the sheet was "
                        f"saved without the values of its formulas. Recalculate it (LibreOffice, "
                        f"or open and save it in Excel) before reading it")


def _piece(name: str, values: tuple[Any, ...], headers: dict[str, int],
           catalog: Catalog) -> Piece:
    lines = tuple(str(values[headers[header]] or "").strip() for header in LINE_HEADERS)
    retuned_line = _retuned_line(name, values[headers[RETUNED_LINE_HEADER]])
    excluded, history_known = _retune_history(name, values, headers, retuned_line)
    relay = _relay(name, values[headers[RELAY_HEADER]])
    slot = str(values[headers[SLOT_HEADER]] or "").strip()
    catalog.check_slot(name, slot)
    return Piece(name=name, slot=slot, lines=lines, relayed=relay == RELAYED_VALUE,
                 retuned_line=retuned_line, excluded_outcomes=excluded,
                 retune_history_known=history_known)


def _relay(name: str, value: Any) -> str:
    text = _text(value)
    if text not in RELAY_VALUES:
        raise DataError(f"{name}: {RELAY_HEADER} says '{text}' "
                        f"(must be {any_of(RELAY_VALUES)})")
    return text


def _on_hold(profile: str, value: Any) -> bool:
    """Whether the player put the build on hold. Without the column, or with the cell empty, the
    build is active."""
    text = _text(value)
    if text and text not in ON_HOLD_VALUES:
        raise DataError(f"{profile}: {ON_HOLD_HEADER} says '{text}' "
                        f"(must be {' or '.join(ON_HOLD_VALUES)}, or empty)")
    return text == ON_HOLD_VALUE


def read_path(profile: str, value: Any) -> str | None:
    """The path the player selected for the build, or None when the cell is empty."""
    text = _text(value)
    if text and text not in PATHS:
        raise DataError(f"{profile}: {PATH_HEADER} says '{text}' "
                        f"(must be {any_of(PATHS)}, or empty)")
    return text or None


def _stop_on_missing_paths(profiles: Iterable[Profile], pieces: Mapping[str, Piece]) -> None:
    """The domain checks it too; here the message says where the path goes in the sheet."""
    missing = [f"{profile.name} ({reason})" for profile in profiles if profile.path is None
               for reason in (why_path_is_needed(profile, pieces),) if reason]
    if missing:
        raise DataError(f"No {PATH_HEADER} for {'; '.join(missing)}. Ask the player which path each "
                        f"build uses ({any_of(PATHS)}) and write it in the "
                        f"{PATH_HEADER} column of the {SUMMARY_TAB} tab (a sheet without that column "
                        f"needs --resize)")


def _whole_counts(profile: str, guide: Mapping[str, float]) -> dict[str, int]:
    """The guide with its counts as whole numbers: a cut decimal would change the player's goal
    without a word (8.5 Power read as 8)."""
    for line, count in guide.items():
        if count != int(count):
            raise DataError(f"The guide for {profile} has {count} for {line} in the {GUIDES_TAB} "
                            f"tab (must be a whole number)")
    return {line: int(count) for line, count in guide.items()}


def _stop_on_old_formless_rows(guides: Mapping[str, Mapping[str, float]],
                               profile_names: list[str]) -> None:
    """An old sheet's Formless counts say nothing about the build's path: they are not guessed."""
    asking = [name for name in profile_names if set(guides.get(name, {})) & set(OLD_FORMLESS_ROWS)]
    if asking:
        raise DataError(f"The {GUIDES_TAB} tab is from before the {PATH_HEADER} column: it has counts "
                        f"in {' or '.join(OLD_FORMLESS_ROWS)} for {', '.join(asking)}. Rebuild the "
                        f"sheet with --resize, which moves them to each build's path")


def _box_is_ticked(piece: str, profile: str, value: Any) -> bool:
    """A profile box is a checkbox: ticked (True), unticked (False) or empty. The template's
    formulas count only True, so nothing else is accepted: a "Yes" or "x" would make the sheet
    and the optimizer disagree on what a profile equips."""
    if value is True:
        return True
    if value is False or value is None:
        return False
    kind = "the text" if isinstance(value, str) else "the value"
    raise DataError(f"{piece}: the {profile} box holds {kind} '{value}' (it must be a checkbox, "
                    f"ticked or unticked: typed text is not a tick, not even TRUE)")


def _retune_history(name: str, values: tuple[Any, ...], headers: dict[str, int],
                    retuned_line: int | None) -> tuple[frozenset[str], bool]:
    """(outcomes recorded as retuned out, whether the R-line history is known). Without the
    optional column, with an empty cell or with "?" in it, the history of a piece with an R line
    is unknown: a cell nobody filled is not taken for "nothing else rolled", which is "none"."""
    if EXCLUDED_OUTCOMES_HEADER not in headers:
        return frozenset(), retuned_line is None
    cell = values[headers[EXCLUDED_OUTCOMES_HEADER]]
    entries = [entry.strip() for entry in str(cell or "").split(",") if entry.strip()]
    if NOTHING_EXCLUDED_MARK in entries and len(entries) > 1:
        raise DataError(f"{name}: '{EXCLUDED_OUTCOMES_HEADER}' says '{NOTHING_EXCLUDED_MARK}' "
                        f"together with other values (write '{NOTHING_EXCLUDED_MARK}' alone, or "
                        f"only the lines that already rolled)")
    history_known = retuned_line is None or (bool(entries) and UNKNOWN_HISTORY_MARK not in entries)
    outcomes = frozenset(entries) - {UNKNOWN_HISTORY_MARK, NOTHING_EXCLUDED_MARK}
    return outcomes, history_known


def _retuned_line(name: str, value: Any) -> int | None:
    """The R line number, or None when the cell is empty. Piece checks that it is 2 to 5."""
    text = _text(value)
    if not text:
        return None
    if text.isdigit():
        return int(text)
    raise DataError(f"{name}: {RETUNED_LINE_HEADER} says '{text}' "
                    f"(must be a line number from 2 to 5, or empty)")


def _stop_on_columns_without_profile(tab_name: str, used_columns: list[str],
                                     profile_names: list[str]) -> None:
    """A profile column (a guide with counts, or checked boxes) whose profile is not in the
    summary tab would be dropped without a word: an empty row between profiles ends the list
    there, so every profile below it would vanish."""
    orphans = [name for name in used_columns if name not in profile_names]
    if orphans:
        not_profiles = "which is not a profile" if len(orphans) == 1 else "which are not profiles"
        raise DataError(f"The {tab_name} tab has a column for {', '.join(orphans)}, {not_profiles} "
                        f"in the {SUMMARY_TAB} tab (is there an empty row between the "
                        f"profiles, or a column left for a profile you removed?)")


def _headers(tab: Worksheet, row: int) -> dict[str, int]:
    """Header text -> zero-based column index."""
    return {str(cell.value).strip(): cell.column - 1 for cell in tab[row] if cell.value is not None}


def _find_header_row(tab: Worksheet, first_header: str) -> int:
    """The first row whose column A is the header, alone or followed by a note in parentheses
    (the blank template says "Profile (in priority order)"). The title "Profile summary (...)"
    above it is not the header."""
    for row in range(1, HEADER_SEARCH_ROWS + 1):
        text = str(tab.cell(row, 1).value or "").strip()
        if text == first_header or text.startswith(f"{first_header} ("):
            return row
    raise DataError(f"Could not find the header row starting with '{first_header}' "
                    f"in the {tab.title} tab")


def _cell(tab: Worksheet, row: int, headers: dict[str, int], header: str) -> Any:
    return tab.cell(row, headers[header] + 1).value if header in headers else None


def _counts_or_none(tab: Worksheet, row: int, headers: dict[str, int],
                    header: str) -> dict[str, int] | None:
    return parse_counts(_cell(tab, row, headers, header), tab.title) if header in headers else None
