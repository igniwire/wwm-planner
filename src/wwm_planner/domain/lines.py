"""Catalog of the lines a piece can have, and how each one is counted against a guide."""
from __future__ import annotations

# Every piece has 5 lines; line 1 is never retuned.
LINES_PER_PIECE = 5
FIRST_LINE = 1
RETUNABLE_LINE_NUMBERS: tuple[int, ...] = (2, 3, 4, 5)

# 8 pieces x 5 lines: every guide must add up to this.
LINES_PER_BUILD = 40

PATH_MAX: frozenset[str] = frozenset(
    {"Max Formless", "Max Stonesplit", "Max Silkbind", "Max Bellstrike", "Max Bamboocut"})
PATH_MIN: frozenset[str] = frozenset(
    {"Min Formless", "Min Stonesplit", "Min Silkbind", "Min Bellstrike", "Min Bamboocut"})

# Lines a retune never rolls: they only come with the piece.
ORIGIN_ONLY: frozenset[str] = frozenset(
    {"Precision", "All Martial", "All Mystic", "Single-Target Mystic", "Area Mystic",
     "DMG vs Boss", "Vs. Player", "Fan %", "Umbrella %", "Mo Blade %", "Art of Drum"})

GODSTATS: frozenset[str] = frozenset(
    {"All Martial", "All Mystic", "Single-Target Mystic", "Area Mystic", "DMG vs Boss",
     "Vs. Player", "Fan %", "Umbrella %", "Mo Blade %", "Art of Drum"})

# Lines whose total must reach the guide (they can never be missing).
CAPPED: frozenset[str] = frozenset({"Crit", "Precision"})

COMMON_LINES: frozenset[str] = frozenset(
    {"Max Phys", "Power", "Crit", "Agility", "Precision", "Min Phys", "Momentum", "Affinity",
     "Body", "Physical Defense", "Max HP"})

# Every line a piece can have (the rows of the sheet's Guides tab).
KNOWN_LINES: frozenset[str] = COMMON_LINES | PATH_MAX | PATH_MIN | ORIGIN_ONLY

# Guide row that some lines count towards (the sheet groups them in one row).
MAX_FORMLESS_OR_STONESPLIT = "Max Formless / Max Stonesplit"
COUNT_AS: dict[str, str] = {
    "Max Formless": MAX_FORMLESS_OR_STONESPLIT,
    "Max Stonesplit": MAX_FORMLESS_OR_STONESPLIT,
}

GUIDE_KEYS: frozenset[str] = (KNOWN_LINES - set(COUNT_AS)) | {MAX_FORMLESS_OR_STONESPLIT}


def count_key(line: str) -> str:
    """The guide row this line counts towards."""
    return COUNT_AS.get(line, line)
