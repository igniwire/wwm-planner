"""The names and the places of the sheet: its tabs, headers, values and sizes. The reader, the
template builder and --resize share them; the longer texts are in sheet_texts.py, the version cell
in sheet_version.py."""
from __future__ import annotations

from collections.abc import Sequence

from wwm_planner.domain.lines import LINES_PER_PIECE

# --- Tabs -------------------------------------------------------------------------------------

SUMMARY_TAB, BUILDS_TAB, INVENTORY_TAB = "Summary", "Builds", "Inventory"
STEPS_TAB, HISTORY_TAB, COMPARISON_TAB = "Steps", "History", "Comparison"
GUIDES_TAB, CATALOG_TAB, HELP_TAB = "Guides", "Catalog", "How to use"
TAB_ORDER = (SUMMARY_TAB, BUILDS_TAB, INVENTORY_TAB, STEPS_TAB, HISTORY_TAB, COMPARISON_TAB,
             GUIDES_TAB, CATALOG_TAB, HELP_TAB)

# Every tab but Summary has its headers in the first row.
HEADER_ROW = 1
FIRST_DATA_ROW = 2


def column_of(headers: Sequence[str], header: str) -> int:
    """The column (1-based) of a header, in a tab whose headers start in column A."""
    return headers.index(header) + 1


# --- Summary ------------------------------------------------------------------------------------

PROFILE_HEADER = "Profile"
PIECES_HEADER, LINES_HEADER = "Pieces", "Lines"
CHANGES_HEADER, EXTRA_HEADER, MISSING_HEADER = "Changes today", "Extra", "Missing"
CHECK_HEADER, ON_HOLD_HEADER, PATH_HEADER = "Check", "On hold", "Path"
SUMMARY_HEADERS = (f"{PROFILE_HEADER} (in priority order)", PIECES_HEADER, LINES_HEADER,
                   CHANGES_HEADER, EXTRA_HEADER, MISSING_HEADER, CHECK_HEADER, ON_HOLD_HEADER,
                   PATH_HEADER)
ON_HOLD_VALUE = "Yes"
# Every value the On hold dropdown offers; empty is "No", and any other value stops the reading.
ON_HOLD_VALUES: tuple[str, ...] = (ON_HOLD_VALUE, "No")

SUMMARY_HEADER_ROW = 3
SUMMARY_FIRST_PROFILE_ROW = SUMMARY_HEADER_ROW + 1
SUMMARY_ON_HOLD_COLUMN = column_of(SUMMARY_HEADERS, ON_HOLD_HEADER)
SUMMARY_PATH_COLUMN = column_of(SUMMARY_HEADERS, PATH_HEADER)

# --- Inventory ----------------------------------------------------------------------------------

PIECE_HEADER, SLOT_HEADER, TIER_HEADER, RELAY_HEADER = "Piece", "Slot", "Tier", "Relay"
LINE_HEADERS: tuple[str, ...] = tuple(f"Line {number}" for number in range(1, LINES_PER_PIECE + 1))
RETUNED_LINE_HEADER = "Line R"
IN_GAME_NAME_HEADER, NOTES_HEADER = "In-game name", "Notes"
# Optional: the template does not have it yet.
EXCLUDED_OUTCOMES_HEADER = "Excluded in R"
# One checkbox column per profile goes between these two groups.
INVENTORY_HEADERS_BEFORE_PROFILES = (PIECE_HEADER, SLOT_HEADER, TIER_HEADER, RELAY_HEADER,
                                     *LINE_HEADERS, RETUNED_LINE_HEADER)
INVENTORY_HEADERS_AFTER_PROFILES = (IN_GAME_NAME_HEADER, NOTES_HEADER, "Values (game order)")
INVENTORY_FIRST_PROFILE_COLUMN = len(INVENTORY_HEADERS_BEFORE_PROFILES) + 1
INVENTORY_PIECE_ROWS = 302      # pieces the inventory holds (rows 2 to 303)

RELAYED_VALUE = "Yes"
# Every value the Relay dropdown offers; any other value stops the reading, because a relayed
# piece read as not relayed would get retunes the game refuses.
RELAY_VALUES: tuple[str, ...] = (RELAYED_VALUE, "No", "Origin")
# The same values as the dropdown shows them: the usual answer first (most pieces are not relayed).
RELAY_DROPDOWN = ("No", RELAYED_VALUE, "Origin")

# --- Steps, History and Builds ------------------------------------------------------------------

FOR_HEADER, STATUS_HEADER, AVAILABLE_HEADER = "For", "Status", "Available"
RETUNED_LINE_TODAY_HEADER, LOOKING_FOR_HEADER = "Line R today", "Looking for"
ALSO_WORKS_HEADER, RESULT_HEADER = "Also works", "Result"
LAST_RETUNE_HEADER, STEP_HEADER = "Last retune", "Step"
STEP_HEADERS = (FOR_HEADER, STATUS_HEADER, AVAILABLE_HEADER, PIECE_HEADER,
                RETUNED_LINE_TODAY_HEADER, LOOKING_FOR_HEADER, ALSO_WORKS_HEADER, RESULT_HEADER,
                LAST_RETUNE_HEADER, STEP_HEADER)
HISTORY_HEADERS = tuple(header for header in STEP_HEADERS if header != AVAILABLE_HEADER)
STATUS_VALUES = ("Pending", "Done", "Discarded")
PENDING_STATUS = STATUS_VALUES[0]
# A step that looks for a piece instead of retuning one starts with this.
SEARCH_PREFIX = "SEARCH"
STEP_ROWS = 128                 # steps the Steps tab formats (rows 2 to 129)
STEP_ROWS_READ = 208            # steps the Builds tab reads (rows 2 to 209)
HISTORY_ROWS = 199              # rows 2 to 200

BUILD_PIECE_HEADERS = (PIECE_HEADER, SLOT_HEADER, *LINE_HEADERS, RETUNED_LINE_HEADER,
                       IN_GAME_NAME_HEADER, NOTES_HEADER)
# What a build block shows of a pending step: (its header there, the Steps column it comes from).
BUILD_STEP_COLUMNS = (("Pending step", STEP_HEADER), ("Piece", PIECE_HEADER),
                      ("Line to change", RETUNED_LINE_TODAY_HEADER),
                      ("Looking for", LOOKING_FOR_HEADER),
                      ("Also works / effect", ALSO_WORKS_HEADER), ("Available", AVAILABLE_HEADER))
BUILD_STEP_HEADERS = tuple(header for header, _ in BUILD_STEP_COLUMNS)
BUILD_PIECE_ROWS = 10           # pieces a build block lists: 8 plus room for mistakes
BUILD_STEP_ROWS = 4             # pending steps a build block lists
# A build block: title, piece headers, pieces, step headers, steps, one blank row.
BUILD_BLOCK_ROWS = 1 + 1 + BUILD_PIECE_ROWS + 1 + BUILD_STEP_ROWS + 1

# --- Comparison ---------------------------------------------------------------------------------

COMPARISON_LABELS = ("Profile", "Pieces marked", "Changes", "Lines counted")
COMPARISON_GUIDE_LABEL = "Guide"
COMPARISON_HEADERS = ("Line", "Guide", "You have", "Difference", "What it means")
COMPARISON_FIRST_LINE_ROW = 8
COMPARISON_PROFILE_CELL = (1, 2)    # B1 (row, column): the profile the player compares

# --- Guides -------------------------------------------------------------------------------------

GUIDE_LINE_HEADER, ORIGIN_ONLY_HEADER = "Line", "Origin only (†)"
ORIGIN_ONLY_YES, ORIGIN_ONLY_NO = "Yes", "No"
GUIDE_TOTAL_ROW = "Total"
GUIDES_FIRST_PROFILE_COLUMN = 2
# Base lines around the godstats, as the Guides rows show them. Formless has no row: it counts as
# the Max or Min of the path in the Summary column "Path" (the dropdown lists it).
GUIDE_ROWS_BEFORE_GODSTATS = (
    "Max Phys", "Power", "Crit", "Agility", "Precision", "Min Phys", "Momentum", "Affinity",
    "Max Stonesplit", "Max Silkbind", "Min Silkbind", "Max Bellstrike", "Min Bellstrike",
    "Max Bamboocut", "Min Stonesplit", "Min Bamboocut")
GUIDE_ROWS_AFTER_GODSTATS = ("Body", "Physical Defense", "Max HP")

# --- Catalog ------------------------------------------------------------------------------------

# The slots and the lines the sheet knows, each with its kind. The armor slots and the base lines
# are fixed by the game; the weapons and the godstats grow with patches.
CATALOG_LINE_HEADER, KIND_HEADER = "Line", "Kind"
ARMOR_KIND, WEAPON_KIND = "Armor", "Weapon"
BASE_KIND, GODSTAT_KIND = "Base", "Godstat"
# The column of each list. A blank column keeps the two Kind columns apart.
CATALOG_SLOT_COLUMN, CATALOG_LINE_COLUMN = 1, 4
CATALOG_RELAY_COLUMN, CATALOG_STATUS_COLUMN = 7, 8
# Rows below the fixed ones where the player adds weapons and godstats (dropdown on Kind).
CATALOG_LAST_ROW = 100
