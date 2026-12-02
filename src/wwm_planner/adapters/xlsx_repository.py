"""Reads the build sheet exported as .xlsx (Repository + Adapter).

The sheet is player-facing and in Spanish; its tab names, headers and values are mapped to
the English domain only here.

Tabs used:
- Resumen: the profiles in priority order (column "Perfil") and, for the oracle test, the
  changes, extra and missing lines the sheet computes.
- Inventario: one row per piece. Columns by header: Pieza, Slot, Relay, Línea 1..5, Línea R,
  one checkbox column per profile and, optionally, "Excluidas en R" (what already rolled on
  the R line, comma-separated; "?" when the history is incomplete).
- Guías: one row per line type and one column per profile, down to the "Total" row.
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
from wwm_planner.domain.profile import Profile

SUMMARY_TAB = "Resumen"
INVENTORY_TAB = "Inventario"
GUIDES_TAB = "Guías"

PROFILE_HEADER = "Perfil"
CHANGES_HEADER = "Cambios hoy"
EXTRA_HEADER = "Sobra"
MISSING_HEADER = "Falta"

PIECE_HEADER = "Pieza"
SLOT_HEADER = "Slot"
RELAY_HEADER = "Relay"
LINE_HEADERS = tuple(f"Línea {number}" for number in range(1, LINES_PER_PIECE + 1))
RETUNED_LINE_HEADER = "Línea R"
EXCLUDED_OUTCOMES_HEADER = "Excluidas en R"
REQUIRED_INVENTORY_HEADERS = (PIECE_HEADER, SLOT_HEADER, RELAY_HEADER, *LINE_HEADERS,
                              RETUNED_LINE_HEADER)

GUIDE_TOTAL_ROW = "Total"
RELAYED_VALUE = "Sí"
UNKNOWN_HISTORY_MARK = "?"
# Values that count as a checked profile box in Inventario.
CHECKED_VALUES = {True, "TRUE", "True", "true", "VERDADERO", 1, "1", "Sí", "x", "X"}

# Slot values in the Spanish sheet -> slot names in the domain. Values not listed (already
# English, or unknown) pass through unchanged; Piece rejects unknown ones.
SLOT_FROM_SHEET = {"Disco": "Disc", "Colgante": "Pendant", "Casco": "Helm", "Pechera": "Chest",
                   "Abanico": "Fan", "Paraguas": "Umbrella", "Tambor": "Drum", "Lanza": "Spear",
                   # Older templates listed these duplicates in the Slot dropdown.
                   "Espada": "Mo Blade", "Lanza larga": "Spear"}

# The Resumen header row is searched for in the first rows of the tab.
HEADER_SEARCH_ROWS = 20
HEADER_ROW = 1
FIRST_DATA_ROW = 2

# PvP guide columns are formulas; without a saved value, a PvP guide is derived from its PvE
# twin by turning DMG vs Boss into Vs. Player.
PVE_SUFFIX = "PvE"
PVP_SUFFIX = "PvP"


@dataclass(frozen=True)
class SummaryRow:
    """What the sheet's Resumen tab computes for one profile (None when the column is absent)."""

    changes: int | None
    extra: Mapping[str, int] | None
    missing: Mapping[str, int] | None


def parse_counts(text: Any) -> dict[str, int]:
    """'1 Min Phys, 2 Power' -> {'Min Phys': 1, 'Power': 2}."""
    if not text:
        return {}
    counts = {}
    for part in str(text).split(","):
        match = re.match(r"\s*(\d+)\s+(.+?)\s*$", part)
        if not match:
            raise DataError(f"Cannot read '{part.strip()}' in the {SUMMARY_TAB} tab "
                            f"(expected a count and a line, e.g. '2 Power')")
        counts[match.group(2)] = int(match.group(1))
    return counts


class XlsxRepository(InventoryRepository):
    def __init__(self, path: str) -> None:
        self._path = path

    def load(self) -> Inventory:
        names = list(self._summary_rows())
        guides = self._guides(names)
        pieces, equipped = self._inventory(names)
        return Inventory(pieces, tuple(Profile(name, guides[name], equipped[name])
                                       for name in names))

    def summary(self) -> Mapping[str, SummaryRow]:
        """Profile name -> what the Resumen tab computes; used by the oracle test."""
        return MappingProxyType(self._summary_rows())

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
        if name not in self._workbook.sheetnames:
            raise DataError(f"The sheet has no {name} tab")
        return self._workbook[name]

    # --- Resumen ------------------------------------------------------------------------

    def _summary_rows(self) -> dict[str, SummaryRow]:
        tab = self._tab(SUMMARY_TAB)
        header_row = _find_header_row(tab, PROFILE_HEADER)
        headers = _headers(tab, header_row)
        rows = {}
        row = header_row + 1
        while tab.cell(row, 1).value:
            name = str(tab.cell(row, 1).value).strip()
            rows[name] = SummaryRow(
                changes=_cell(tab, row, headers, CHANGES_HEADER),
                extra=_counts_or_none(tab, row, headers, EXTRA_HEADER),
                missing=_counts_or_none(tab, row, headers, MISSING_HEADER))
            row += 1
        if not rows:
            raise DataError(f"The {SUMMARY_TAB} tab has no profiles")
        return rows

    # --- Guías --------------------------------------------------------------------------

    def _guides(self, profile_names: list[str]) -> dict[str, dict[str, int]]:
        tab = self._tab(GUIDES_TAB)
        headers = _headers(tab, HEADER_ROW)
        guides: dict[str, dict[str, int]] = {name: {} for name in profile_names}
        row = FIRST_DATA_ROW
        while True:
            guide_row = tab.cell(row, 1).value
            if guide_row is None or str(guide_row).strip() == GUIDE_TOTAL_ROW:
                break
            for name in profile_names:
                if name not in headers:
                    continue
                count = tab.cell(row, headers[name] + 1).value
                if isinstance(count, (int, float)) and count:
                    guides[name][str(guide_row).strip()] = int(count)
            row += 1
        _derive_unsaved_pvp_guides(guides)
        for name, guide in guides.items():
            if not guide:
                raise DataError(f"Could not find the guide for {name} in the {GUIDES_TAB} tab")
        return guides

    # --- Inventario ---------------------------------------------------------------------

    def _inventory(self, profile_names: list[str]) -> tuple[dict[str, Piece], dict[str, list[str]]]:
        tab = self._tab(INVENTORY_TAB)
        headers = _headers(tab, HEADER_ROW)
        missing_headers = [h for h in REQUIRED_INVENTORY_HEADERS if h not in headers]
        if missing_headers:
            raise DataError(f"The {INVENTORY_TAB} tab is missing columns: {missing_headers}")
        pieces: dict[str, Piece] = {}
        equipped: dict[str, list[str]] = {name: [] for name in profile_names}
        for values in tab.iter_rows(min_row=FIRST_DATA_ROW, values_only=True):
            name = values[headers[PIECE_HEADER]]
            if not name:
                continue
            name = str(name).strip()
            if name in pieces:
                raise DataError(f"Duplicate piece in the {INVENTORY_TAB} tab: {name}")
            pieces[name] = _piece(name, values, headers)
            for profile_name in profile_names:
                if profile_name in headers and values[headers[profile_name]] in CHECKED_VALUES:
                    equipped[profile_name].append(name)
        return pieces, equipped


def _piece(name: str, values: tuple[Any, ...], headers: dict[str, int]) -> Piece:
    lines = tuple(str(values[headers[header]] or "").strip() for header in LINE_HEADERS)
    retuned_line = values[headers[RETUNED_LINE_HEADER]]
    retuned_line = int(retuned_line) if retuned_line not in (None, "") else None
    has_history_column = EXCLUDED_OUTCOMES_HEADER in headers
    excluded: frozenset[str] = frozenset()
    history_known = retuned_line is None or has_history_column
    if has_history_column and values[headers[EXCLUDED_OUTCOMES_HEADER]]:
        entries = [entry.strip() for entry in
                   str(values[headers[EXCLUDED_OUTCOMES_HEADER]]).split(",") if entry.strip()]
        if UNKNOWN_HISTORY_MARK in entries:
            history_known = retuned_line is None
        excluded = frozenset(entry for entry in entries if entry != UNKNOWN_HISTORY_MARK)
    slot = str(values[headers[SLOT_HEADER]]).strip()
    return Piece(name=name, slot=SLOT_FROM_SHEET.get(slot, slot), lines=lines,
                 relayed=str(values[headers[RELAY_HEADER]]).strip() == RELAYED_VALUE,
                 retuned_line=retuned_line, excluded_outcomes=excluded,
                 retune_history_known=history_known)


def _derive_unsaved_pvp_guides(guides: dict[str, dict[str, int]]) -> None:
    for name in guides:
        if sum(guides[name].values()) or not name.endswith(PVP_SUFFIX):
            continue
        pve_guide = guides.get(name[:-len(PVP_SUFFIX)] + PVE_SUFFIX)
        if not pve_guide:
            continue
        guide = dict(pve_guide)
        guide["Vs. Player"] = guide.pop("DMG vs Boss", 0) + guide.get("Vs. Player", 0)
        guides[name] = {row: count for row, count in guide.items() if count}


def _headers(tab: Worksheet, row: int) -> dict[str, int]:
    """Header text -> zero-based column index."""
    return {str(cell.value).strip(): cell.column - 1 for cell in tab[row] if cell.value is not None}


def _find_header_row(tab: Worksheet, first_header: str) -> int:
    """The first row whose column A is the header, alone or followed by a note after a space
    (the blank template says "Perfil (en orden de prioridad)")."""
    for row in range(1, HEADER_SEARCH_ROWS + 1):
        text = str(tab.cell(row, 1).value or "").strip()
        if text == first_header or text.startswith(f"{first_header} "):
            return row
    raise DataError(f"Could not find the header row starting with '{first_header}' "
                    f"in the {tab.title} tab")


def _cell(tab: Worksheet, row: int, headers: dict[str, int], header: str) -> Any:
    return tab.cell(row, headers[header] + 1).value if header in headers else None


def _counts_or_none(tab: Worksheet, row: int, headers: dict[str, int],
                    header: str) -> dict[str, int] | None:
    return parse_counts(_cell(tab, row, headers, header)) if header in headers else None
