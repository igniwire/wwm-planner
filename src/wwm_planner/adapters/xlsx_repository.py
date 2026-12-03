"""Reads the build sheet exported as .xlsx (Repository + Adapter).

The sheet is the English template (plantilla/wwm-builds-sheet.xlsx), which Claude fills from
whatever the player brings; its tab names, headers and values are mapped to the domain only here.

Tabs used:
- Summary: the profiles in priority order (column "Profile") and, for the oracle test, the
  changes, extra and missing lines the sheet computes.
- Inventory: one row per piece. Columns by header: Piece, Slot, Relay, Line 1..5, Line R, one
  checkbox column per profile and, optionally, "Excluded in R" (what already rolled on the R
  line, comma-separated; "?" when the history is incomplete).
- Guides: one row per line type and one column per profile, down to the "Total" row.
"""
from __future__ import annotations

import re
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property
from types import MappingProxyType
from typing import Any

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from wwm_planner.adapters.repository import InventoryRepository
from wwm_planner.domain.errors import DataError
from wwm_planner.domain.inventory import Inventory
from wwm_planner.domain.lines import LINES_PER_PIECE
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile, pvp_guide


@dataclass(frozen=True)
class SheetLayout:
    """The tab names, headers and values of the sheet."""

    summary_tab: str
    inventory_tab: str
    guides_tab: str
    profile_header: str
    changes_header: str
    extra_header: str
    missing_header: str
    piece_header: str
    line_header_prefix: str
    retuned_line_header: str
    excluded_outcomes_header: str
    relayed_value: str
    # Every value the Relay dropdown offers; any other value stops the reading, because a
    # relayed piece read as not relayed would get retunes the game refuses.
    relay_values: tuple[str, ...]
    slot_header: str = "Slot"
    relay_header: str = "Relay"
    guide_total_row: str = "Total"

    @property
    def line_headers(self) -> tuple[str, ...]:
        return tuple(f"{self.line_header_prefix} {number}"
                     for number in range(1, LINES_PER_PIECE + 1))

    @property
    def required_inventory_headers(self) -> tuple[str, ...]:
        return (self.piece_header, self.slot_header, self.relay_header, *self.line_headers,
                self.retuned_line_header)


SHEET_LAYOUT = SheetLayout(
    summary_tab="Summary", inventory_tab="Inventory", guides_tab="Guides",
    profile_header="Profile", changes_header="Changes today", extra_header="Extra",
    missing_header="Missing", piece_header="Piece", line_header_prefix="Line",
    retuned_line_header="Line R", excluded_outcomes_header="Excluded in R", relayed_value="Yes",
    relay_values=("Yes", "No", "Origin"))

# The tab that tells the old Spanish sheet, which is no longer read.
OLD_SPANISH_SUMMARY_TAB = "Resumen"

UNKNOWN_HISTORY_MARK = "?"

# The summary header row is searched for in the first rows of the tab.
HEADER_SEARCH_ROWS = 20
HEADER_ROW = 1
FIRST_DATA_ROW = 2

# PvP guide columns are formulas; without a saved value, a PvP guide is taken from its PvE twin
# (the profile named the same with PvE instead of PvP) through the domain rule pvp_guide.
PVE_SUFFIX = "PvE"
PVP_SUFFIX = "PvP"


@dataclass(frozen=True)
class SummaryRow:
    """What the sheet's summary tab computes for one profile (None when the column is absent)."""

    changes: int | None
    extra: Mapping[str, int] | None
    missing: Mapping[str, int] | None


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
        names = list(self._summary_rows)
        guides, derived_from = self._guides(names)
        pieces, equipped = self._inventory(names)
        return Inventory(pieces, tuple(Profile(name, guides[name], equipped[name],
                                               guide_derived_from=derived_from.get(name))
                                       for name in names))

    def summary(self) -> Mapping[str, SummaryRow]:
        """Profile name -> what the summary tab computes; used by the oracle test."""
        return MappingProxyType(self._summary_rows)

    @cached_property
    def _workbook(self) -> Workbook:
        try:
            return openpyxl.load_workbook(self._path, data_only=True)
        except FileNotFoundError:
            raise DataError(f"File not found: {self._path}") from None
        except (InvalidFileException, zipfile.BadZipFile):
            raise DataError(f"Cannot open {self._path} as a spreadsheet "
                            f"(export the sheet as .xlsx)") from None

    def _tab(self, name: str) -> Worksheet:
        sheetnames = self._workbook.sheetnames
        if (name == SHEET_LAYOUT.summary_tab and name not in sheetnames
                and OLD_SPANISH_SUMMARY_TAB in sheetnames):
            raise DataError(f"This is the old Spanish sheet (it has a {OLD_SPANISH_SUMMARY_TAB} tab): "
                            f"the optimizer reads only the English template. Copy the data into "
                            f"plantilla/wwm-builds-sheet.xlsx first, then check it")
        if name not in sheetnames:
            raise DataError(f"The sheet has no {name} tab")
        return self._workbook[name]

    # --- Summary --------------------------------------------------------------------------

    @cached_property
    def _summary_rows(self) -> dict[str, SummaryRow]:
        """Read once: load() takes the profile names, summary() the computed values."""
        layout = SHEET_LAYOUT
        tab = self._tab(layout.summary_tab)
        header_row = _find_header_row(tab, layout.profile_header)
        headers = _headers(tab, header_row)
        rows = {}
        row = header_row + 1
        while tab.cell(row, 1).value:
            name = str(tab.cell(row, 1).value).strip()
            rows[name] = SummaryRow(
                changes=_cell(tab, row, headers, layout.changes_header),
                extra=_counts_or_none(tab, row, headers, layout.extra_header),
                missing=_counts_or_none(tab, row, headers, layout.missing_header))
            row += 1
        if not rows:
            raise DataError(f"The {layout.summary_tab} tab has no profiles")
        return rows

    # --- Guides -------------------------------------------------------------------------

    def _guides(self, profile_names: list[str]
                ) -> tuple[dict[str, dict[str, int]], dict[str, str]]:
        """(profile name -> guide, PvP profile name -> the PvE profile its guide came from)."""
        layout = SHEET_LAYOUT
        tab = self._tab(layout.guides_tab)
        headers = _headers(tab, HEADER_ROW)
        columns = {name: column for name, column in headers.items() if column > 0}
        counts: dict[str, dict[str, int]] = {name: {} for name in columns}
        row = FIRST_DATA_ROW
        while True:
            guide_row = tab.cell(row, 1).value
            if guide_row is None or str(guide_row).strip() == layout.guide_total_row:
                break
            for name, column in columns.items():
                count = tab.cell(row, column + 1).value
                if isinstance(count, (int, float)) and not isinstance(count, bool) and count:
                    counts[name][str(guide_row).strip()] = int(count)
            row += 1
        _stop_on_columns_without_profile(
            layout.guides_tab, [name for name, guide in counts.items() if guide], profile_names,
            layout)
        guides = {name: counts.get(name, {}) for name in profile_names}
        derived_from = _derive_unsaved_pvp_guides(guides)
        for name, guide in guides.items():
            if not guide:
                raise DataError(f"Could not find the guide for {name} "
                                f"in the {layout.guides_tab} tab")
        return guides, derived_from

    # --- Inventory --------------------------------------------------------------------

    def _inventory(self, profile_names: list[str]
                   ) -> tuple[dict[str, Piece], dict[str, list[str]]]:
        layout = SHEET_LAYOUT
        tab = self._tab(layout.inventory_tab)
        headers = _headers(tab, HEADER_ROW)
        missing_headers = [h for h in layout.required_inventory_headers if h not in headers]
        if missing_headers:
            raise DataError(f"The {layout.inventory_tab} tab is missing columns: "
                            f"{missing_headers}")
        pieces: dict[str, Piece] = {}
        equipped: dict[str, list[str]] = {name: [] for name in profile_names}
        # A checkbox cell holds True; no other inventory column does.
        checkbox_columns: set[str] = set()
        for values in tab.iter_rows(min_row=FIRST_DATA_ROW, values_only=True):
            name = values[headers[layout.piece_header]]
            if not name:
                continue
            name = str(name).strip()
            if name in pieces:
                raise DataError(f"Duplicate piece in the {layout.inventory_tab} tab: {name}")
            pieces[name] = _piece(name, values, headers, layout)
            checkbox_columns.update(header for header, column in headers.items()
                                    if values[column] is True)
            for profile_name in profile_names:
                if profile_name in headers and _box_is_ticked(name, profile_name,
                                                              values[headers[profile_name]]):
                    equipped[profile_name].append(name)
        _stop_on_columns_without_profile(
            layout.inventory_tab, [h for h in headers if h in checkbox_columns], profile_names,
            layout)
        return pieces, equipped


def _piece(name: str, values: tuple[Any, ...], headers: dict[str, int],
           layout: SheetLayout) -> Piece:
    lines = tuple(str(values[headers[header]] or "").strip() for header in layout.line_headers)
    retuned_line = _retuned_line(name, values[headers[layout.retuned_line_header]], layout)
    excluded, history_known = _retune_history(values, headers, layout, retuned_line)
    slot = str(values[headers[layout.slot_header]]).strip()
    return Piece(name=name, slot=slot, lines=lines,
                 relayed=_relay(name, values[headers[layout.relay_header]], layout)
                 == layout.relayed_value,
                 retuned_line=retuned_line, excluded_outcomes=excluded,
                 retune_history_known=history_known)


def _relay(name: str, value: Any, layout: SheetLayout) -> str:
    text = str(value if value is not None else "").strip()
    if text not in layout.relay_values:
        raise DataError(f"{name}: {layout.relay_header} says '{text}' "
                        f"(must be {', '.join(layout.relay_values[:-1])} or {layout.relay_values[-1]})")
    return text


def _box_is_ticked(piece: str, profile: str, value: Any) -> bool:
    """A profile box is a checkbox: ticked (True), unticked (False) or empty. The template's
    formulas count only True, so nothing else is accepted: a "Yes" or "x" would make the sheet
    and the optimizer disagree on what a profile equips."""
    if value is True:
        return True
    if value is False or value is None:
        return False
    raise DataError(f"{piece}: the {profile} box says '{value}' "
                    f"(must be a ticked or unticked checkbox: TRUE or FALSE)")


def _retune_history(values: tuple[Any, ...], headers: dict[str, int], layout: SheetLayout,
                    retuned_line: int | None) -> tuple[frozenset[str], bool]:
    """(outcomes recorded as retuned out, whether the R-line history is known). Without the
    optional column, or with "?" in it, the history of a piece with an R line is unknown."""
    if layout.excluded_outcomes_header not in headers:
        return frozenset(), retuned_line is None
    cell = values[headers[layout.excluded_outcomes_header]]
    entries = [entry.strip() for entry in str(cell or "").split(",") if entry.strip()]
    history_known = retuned_line is None or UNKNOWN_HISTORY_MARK not in entries
    return frozenset(entry for entry in entries if entry != UNKNOWN_HISTORY_MARK), history_known


def _retuned_line(name: str, value: Any, layout: SheetLayout) -> int | None:
    """The R line number, or None when the cell is empty. Piece checks that it is 2 to 5."""
    text = str(value if value is not None else "").strip()
    if not text:
        return None
    if text.isdigit():
        return int(text)
    raise DataError(f"{name}: {layout.retuned_line_header} says '{text}' "
                    f"(must be a line number from 2 to 5, or empty)")


def _stop_on_columns_without_profile(tab_name: str, used_columns: list[str],
                                     profile_names: list[str], layout: SheetLayout) -> None:
    """A profile column (a guide with counts, or checked boxes) whose profile is not in the
    summary tab would be dropped without a word: an empty row between profiles ends the list
    there, so every profile below it would vanish."""
    orphans = [name for name in used_columns if name not in profile_names]
    if orphans:
        not_profiles = "which is not a profile" if len(orphans) == 1 else "which are not profiles"
        raise DataError(f"The {tab_name} tab has a column for {', '.join(orphans)}, {not_profiles} "
                        f"in the {layout.summary_tab} tab (is there an empty row between the "
                        f"profiles, or a column left for a profile you removed?)")


def _derive_unsaved_pvp_guides(guides: dict[str, dict[str, int]]) -> dict[str, str]:
    """Fills in each PvP guide with no saved value from its PvE twin; returns PvP profile name ->
    PvE profile name for the guides it derived."""
    derived_from = {}
    for name in guides:
        if sum(guides[name].values()) or not name.endswith(PVP_SUFFIX):
            continue
        pve_name = name[:-len(PVP_SUFFIX)] + PVE_SUFFIX
        pve_guide = guides.get(pve_name)
        if not pve_guide:
            continue
        guides[name] = pvp_guide(pve_guide)
        derived_from[name] = pve_name
    return derived_from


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
