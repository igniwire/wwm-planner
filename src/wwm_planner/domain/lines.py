"""The base lines every catalog has, and how each line is counted against a guide."""
from __future__ import annotations

# Every piece has 5 lines; line 1 is never retuned.
LINES_PER_PIECE = 5
FIRST_LINE = 1
RETUNABLE_LINE_NUMBERS: tuple[int, ...] = (2, 3, 4, 5)

# 8 pieces x 5 lines: every guide must add up to this.
LINES_PER_BUILD = 40

# The path families the player can select for a build: each has a Max and a Min line.
PATHS: tuple[str, ...] = ("Bellstrike", "Silkbind", "Bamboocut", "Stonesplit")
# Formless is not a path: its lines count as the Max or Min of the path the build selected.
MAX_FORMLESS, MIN_FORMLESS = "Max Formless", "Min Formless"
FORMLESS_LINES: frozenset[str] = frozenset({MAX_FORMLESS, MIN_FORMLESS})
PATH_MAX: frozenset[str] = frozenset(f"Max {path}" for path in PATHS) | {MAX_FORMLESS}
PATH_MIN: frozenset[str] = frozenset(f"Min {path}" for path in PATHS) | {MIN_FORMLESS}

# Lines whose total must reach the guide (they can never be missing).
CAPPED: frozenset[str] = frozenset({"Crit", "Precision"})

COMMON_LINES: frozenset[str] = frozenset(
    {"Max Phys", "Power", "Crit", "Agility", "Precision", "Min Phys", "Momentum", "Affinity",
     "Body", "Physical Defense", "Max HP"})

# Every line that is not a godstat. Godstats are the catalog's (domain/catalog.py).
BASE_LINES: frozenset[str] = COMMON_LINES | PATH_MAX | PATH_MIN

# Base lines a retune never rolls: they only come with the piece (godstats never roll either).
ORIGIN_ONLY_BASE_LINES: frozenset[str] = frozenset({"Precision"})

# Every guide row that is not a godstat. Formless has none: it counts in its build's path.
BASE_GUIDE_ROWS: frozenset[str] = BASE_LINES - FORMLESS_LINES
# The guide rows of the paths: a guide that asks for one needs its build's path.
PATH_GUIDE_ROWS: frozenset[str] = (PATH_MAX | PATH_MIN) - FORMLESS_LINES


def count_key(line: str, path: str | None) -> str:
    """The guide row this line counts towards in a build that selected this path. The same piece
    can count differently in two builds. Without a path a Formless line stays apart (validation
    stops a build that equips one)."""
    if path is None or line not in FORMLESS_LINES:
        return line
    return f"Max {path}" if line == MAX_FORMLESS else f"Min {path}"


def is_godstat(row: str) -> bool:
    """A guide row or line that is not a base one. Only meaningful after validation, which
    stops on any row the catalog does not list."""
    return row not in BASE_LINES and row not in BASE_GUIDE_ROWS
