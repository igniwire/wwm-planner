"""The base lines every catalog has, and how each line is counted against a guide."""
from __future__ import annotations

# Every piece has 5 lines; line 1 is never retuned.
LINES_PER_PIECE = 5
FIRST_LINE = 1
RETUNABLE_LINE_NUMBERS: tuple[int, ...] = (2, 3, 4, 5)

# 8 pieces x 5 lines: every guide must add up to this.
LINES_PER_BUILD = 40

# The martial paths: each has a Max and a Min line.
PATHS: tuple[str, ...] = ("Formless", "Stonesplit", "Silkbind", "Bellstrike", "Bamboocut")
PATH_MAX: frozenset[str] = frozenset(f"Max {path}" for path in PATHS)
PATH_MIN: frozenset[str] = frozenset(f"Min {path}" for path in PATHS)

# Lines whose total must reach the guide (they can never be missing).
CAPPED: frozenset[str] = frozenset({"Crit", "Precision"})

COMMON_LINES: frozenset[str] = frozenset(
    {"Max Phys", "Power", "Crit", "Agility", "Precision", "Min Phys", "Momentum", "Affinity",
     "Body", "Physical Defense", "Max HP"})

# Every line that is not a godstat. Godstats are the catalog's (domain/catalog.py).
BASE_LINES: frozenset[str] = COMMON_LINES | PATH_MAX | PATH_MIN

# Base lines a retune never rolls: they only come with the piece (godstats never roll either).
ORIGIN_ONLY_BASE_LINES: frozenset[str] = frozenset({"Precision"})

# Guide row that some lines count towards (the sheet groups them in one row).
MAX_FORMLESS_OR_STONESPLIT = "Max Formless / Max Stonesplit"
COUNT_AS: dict[str, str] = {
    "Max Formless": MAX_FORMLESS_OR_STONESPLIT,
    "Max Stonesplit": MAX_FORMLESS_OR_STONESPLIT,
}

# Every guide row that is not a godstat.
BASE_GUIDE_ROWS: frozenset[str] = (BASE_LINES - set(COUNT_AS)) | {MAX_FORMLESS_OR_STONESPLIT}


def count_key(line: str) -> str:
    """The guide row this line counts towards."""
    return COUNT_AS.get(line, line)


def is_godstat(row: str) -> bool:
    """A guide row or line that is not a base one. Only meaningful after validation, which
    stops on any row the catalog does not list."""
    return row not in BASE_LINES and row not in BASE_GUIDE_ROWS
