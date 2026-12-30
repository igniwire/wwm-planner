"""Fills the English template the way Claude does in claude.ai: openpyxl writes the player's data
into the white and lime cells and leaves every formula and data validation in place. Shared by
the template layout test and the LibreOffice test."""
import datetime
from pathlib import Path

from fixture_paths import TEMPLATE
from openpyxl import load_workbook

from wwm_planner.domain.inventory import Inventory

# Fixed places in the template (the reader finds columns by header; Claude writes by place).
FIRST_DATA_ROW = 2
SUMMARY_FIRST_ROW = 4
SUMMARY_ON_HOLD_COLUMN, SUMMARY_PATH_COLUMN = 8, 9
# Profile slots in the template: Summary A4:A11 hold example names the player replaces.
PROFILE_SLOTS = 8
GUIDES_FIRST_PROFILE_COLUMN = 2
PIECE_COLUMN, SLOT_COLUMN, RELAY_COLUMN, FIRST_LINE_COLUMN, LINE_R_COLUMN = 1, 2, 4, 5, 10
INVENTORY_FIRST_PROFILE_COLUMN = 11
STEPS_FOR, STEPS_STATUS, STEPS_PIECE, STEPS_LINE_R, STEPS_LOOKING_FOR, STEPS_RETUNED, STEPS_NUMBER = \
    1, 2, 4, 5, 6, 9, 10
COMPARISON_PROFILE_CELL = "B1"

# One pending step for the profiles at these positions in priority order, written in "For" as
# SKILL.md says (comma and space). Not the first profile, and not all of them, so a step listed
# under every build, or only under the first profile it names, would be caught.
PENDING_STEP_PROFILES = (1, 3)
FOR_SEPARATOR = ", "
PENDING_STEP = {"number": 7, "piece": "Bracer P", "line": "Min Phys", "looking_for": "Max Phys"}
PENDING_STEP_RETUNED = datetime.datetime(2026, 1, 1)


def fill_template(inventory: Inventory, path: Path, template: Path = TEMPLATE,
                  compared: int = 0) -> None:
    """Profiles, guides, pieces, one pending step and the lime cells (Comparison shows #N/A
    until its B1 names a profile). Example names in slots the inventory does not use are
    cleared, as Claude does for a player with fewer than 8 profiles. template: the committed
    one, or another blank sheet with 8 profile slots (an older template, say).
    compared: position of the profile Comparison shows."""
    workbook = load_workbook(template)
    summary, pieces, guides, steps = (workbook[tab] for tab in ("Summary", "Inventory", "Guides", "Steps"))
    guide_rows = {guides.cell(row, 1).value: row for row in range(FIRST_DATA_ROW, guides.max_row + 1)}
    for offset in range(PROFILE_SLOTS):
        summary.cell(SUMMARY_FIRST_ROW + offset, 1).value = None
    for offset, profile in enumerate(inventory.profiles):
        summary.cell(SUMMARY_FIRST_ROW + offset, 1).value = profile.name
        if profile.on_hold:
            summary.cell(SUMMARY_FIRST_ROW + offset, SUMMARY_ON_HOLD_COLUMN).value = "Yes"
        summary.cell(SUMMARY_FIRST_ROW + offset, SUMMARY_PATH_COLUMN).value = profile.path
        for line, count in profile.guide.items():
            guides.cell(guide_rows[line], GUIDES_FIRST_PROFILE_COLUMN + offset).value = count
    for row, piece in enumerate(inventory.pieces.values(), start=FIRST_DATA_ROW):
        pieces.cell(row, PIECE_COLUMN).value = piece.name
        pieces.cell(row, SLOT_COLUMN).value = piece.slot
        pieces.cell(row, RELAY_COLUMN).value = "Yes" if piece.relayed else "No"
        for index, line in enumerate(piece.lines):
            pieces.cell(row, FIRST_LINE_COLUMN + index).value = line
        pieces.cell(row, LINE_R_COLUMN).value = piece.retuned_line
        for offset, profile in enumerate(inventory.profiles):
            pieces.cell(row, INVENTORY_FIRST_PROFILE_COLUMN + offset).value = piece.name in profile.equipped
    step = {STEPS_FOR: FOR_SEPARATOR.join(inventory.profiles[position].name
                                          for position in PENDING_STEP_PROFILES),
            STEPS_STATUS: "Pending",
            STEPS_PIECE: PENDING_STEP["piece"], STEPS_LINE_R: PENDING_STEP["line"],
            STEPS_LOOKING_FOR: PENDING_STEP["looking_for"], STEPS_RETUNED: PENDING_STEP_RETUNED,
            STEPS_NUMBER: PENDING_STEP["number"]}
    for column, value in step.items():
        steps.cell(FIRST_DATA_ROW, column).value = value
    workbook["Comparison"][COMPARISON_PROFILE_CELL] = inventory.profiles[compared].name
    workbook.save(path)
