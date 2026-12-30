"""Build the sheets the skill's conversation evals use (skill/wwm-planner/evals/<case>/files/).

Usage: python tests/make_eval_sheets.py

Every sheet is the sample (fixtures/sample_sheet_rev181.xlsx) written into the English template
the way Claude fills it (template_filling.py), then recalculated with LibreOffice, except where a
case needs the sheet broken in one place:

- player.xlsx            the sample, recalculated: what a player brings back to a conversation.
- relay-typo.xlsx        one Relay cell says "Si": the reader stops and names the cell.
- not-recalculated.xlsx  filled with openpyxl and never recalculated: no computed values.
- missing-guide.xlsx     the guide column of one PvP profile is empty: Claude must ask for it.

The pending step template_filling.py writes names its profiles by position; here its "For" names
the profiles that equip its piece, as a player's sheet would (the first eval runs all stopped to
ask about the mismatch).

Needs LibreOffice and a Python that imports uno (see test_sheet_in_libreoffice.py). The data is
the sample's, made up: no player's sheet goes into the evals.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from openpyxl import load_workbook

from fixture_paths import FIXTURE, HERE
from template_filling import (
    FIRST_DATA_ROW,
    FOR_SEPARATOR,
    GUIDES_FIRST_PROFILE_COLUMN,
    PENDING_STEP,
    PIECE_COLUMN,
    RELAY_COLUMN,
    STEPS_FOR,
    fill_template,
)
from test_sheet_in_libreoffice import RECALCULATE_SCRIPT, RECALCULATE_SECONDS, find_libreoffice
from wwm_planner.adapters import XlsxRepository
from wwm_planner.domain.inventory import Inventory

REPOSITORY = Path(HERE).parent
EVALS = REPOSITORY / "skill" / "wwm-planner" / "evals"
CLEAN_XLSX = REPOSITORY / "tools" / "clean_xlsx.py"

RELAY_TYPO_PIECE, RELAY_TYPO_VALUE = "Bracer E", "Si"
MISSING_GUIDE_PROFILE = "Jade PvP"

# Which sheet each case gets, as files/<name>.
CASE_SHEETS = {
    "first-conversation": "player.xlsx",
    "verify-all": "player.xlsx",
    "sheet-error": "relay-typo.xlsx",
    "not-recalculated-sheet": "not-recalculated.xlsx",
    "before-retune": "player.xlsx",
    "retune-result": "player.xlsx",
    "new-piece": "player.xlsx",
    "precision-by-retune": "player.xlsx",
    "missing-guide": "missing-guide.xlsx",
    "unknown-weapon": "player.xlsx",
    "pvp-attunements": "player.xlsx",
    "english-player": "player.xlsx",
}


def name_the_profiles_of_the_pending_step(path: Path, inventory: Inventory) -> None:
    workbook = load_workbook(path)
    workbook["Steps"].cell(FIRST_DATA_ROW, STEPS_FOR).value = FOR_SEPARATOR.join(
        profile.name for profile in inventory.profiles if PENDING_STEP["piece"] in profile.equipped)
    workbook.save(path)


def set_relay_typo(path: Path) -> None:
    workbook = load_workbook(path)
    pieces = workbook["Inventory"]
    row = next(row for row in range(FIRST_DATA_ROW, pieces.max_row + 1)
               if pieces.cell(row, PIECE_COLUMN).value == RELAY_TYPO_PIECE)
    pieces.cell(row, RELAY_COLUMN).value = RELAY_TYPO_VALUE
    workbook.save(path)


def clear_guide(path: Path) -> None:
    workbook = load_workbook(path)
    summary, guides = workbook["Summary"], workbook["Guides"]
    position = [summary.cell(row, 1).value for row in range(4, 12)].index(MISSING_GUIDE_PROFILE)
    for row in range(FIRST_DATA_ROW, guides.max_row + 1):
        cell = guides.cell(row, GUIDES_FIRST_PROFILE_COLUMN + position)
        if isinstance(cell.value, (int, float)):
            cell.value = None
    workbook.save(path)


def build(folder: Path, name: str, change: Callable[[Path], None] | None, recalculate: bool) -> Path:
    soffice, uno_python = find_libreoffice() or sys.exit("LibreOffice, or a Python that imports uno, was not found")
    filled, output = folder / f"filled-{name}", folder / name
    inventory = XlsxRepository(FIXTURE).load()
    fill_template(inventory, filled)
    name_the_profiles_of_the_pending_step(filled, inventory)
    if change:
        change(filled)
    if recalculate:
        subprocess.run([uno_python, str(RECALCULATE_SCRIPT), soffice, str(filled), str(folder / f"raw-{name}")],
                       check=True, timeout=RECALCULATE_SECONDS)
        filled = folder / f"raw-{name}"
    subprocess.run([sys.executable, "-I", str(CLEAN_XLSX), str(filled), str(output)], check=True)
    return output


def main() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        sheets = {
            "player.xlsx": build(folder, "player.xlsx", None, recalculate=True),
            "relay-typo.xlsx": build(folder, "relay-typo.xlsx", set_relay_typo, recalculate=True),
            "not-recalculated.xlsx": build(folder, "not-recalculated.xlsx", None, recalculate=False),
            "missing-guide.xlsx": build(folder, "missing-guide.xlsx", clear_guide, recalculate=True),
        }
        for case, sheet in CASE_SHEETS.items():
            files = EVALS / case / "files"
            files.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(sheets[sheet], files / sheet)
            print(f"{case}/files/{sheet}")


if __name__ == "__main__":
    main()
