"""What one sheet holds: its profile slots, its catalog, and the rows that follow from them."""
from __future__ import annotations

from dataclasses import dataclass

from wwm_planner.adapters.sheet_schema import GUIDE_ROWS_AFTER_GODSTATS, GUIDE_ROWS_BEFORE_GODSTATS
from wwm_planner.domain.catalog import DEFAULT_GODSTATS, DEFAULT_WEAPONS
from wwm_planner.domain.lines import MAX_FORMLESS, MIN_FORMLESS, PATH_GUIDE_ROWS
from wwm_planner.domain.slots import ARMOR_SLOTS

TEMPLATE_PROFILE_SLOTS = 8
PROFILE_KINDS = ("PvE", "PvP")


def example_profiles(count: int) -> tuple[str, ...]:
    """Example names the player writes over: Build 1 PvE, Build 1 PvP, Build 2 PvE…"""
    kinds = len(PROFILE_KINDS)
    return tuple(f"Build {index // kinds + 1} {PROFILE_KINDS[index % kinds]}"
                 for index in range(count))


EXAMPLE_PROFILES = example_profiles(TEMPLATE_PROFILE_SLOTS)


@dataclass(frozen=True)
class SheetLayout:
    """What a sheet holds: its profile slots (example names) and its catalog, in sheet order.
    rows_before_godstats: other than the default only to describe an older sheet (--resize)."""

    profiles: tuple[str, ...] = EXAMPLE_PROFILES
    weapons: tuple[str, ...] = DEFAULT_WEAPONS
    godstats: tuple[str, ...] = DEFAULT_GODSTATS
    rows_before_godstats: tuple[str, ...] = GUIDE_ROWS_BEFORE_GODSTATS

    @property
    def profile_count(self) -> int:
        return len(self.profiles)

    @property
    def slots(self) -> tuple[str, ...]:
        """The armor slots (fixed by the game), then the weapons."""
        return (*ARMOR_SLOTS, *self.weapons)

    @property
    def guide_rows(self) -> tuple[str, ...]:
        return (*self.rows_before_godstats, *self.godstats, *GUIDE_ROWS_AFTER_GODSTATS)

    @property
    def lines(self) -> tuple[str, ...]:
        """Every line a piece can have: the base lines (fixed by the game), then the godstats."""
        return (*BASE_LINE_ORDER, *self.godstats)


def _base_line_order() -> tuple[str, ...]:
    """The base lines in the order of the Guides rows, with the Formless lines, which have none:
    the Max before the paths' lines and the Min after them."""
    first_path_row = min(GUIDE_ROWS_BEFORE_GODSTATS.index(row) for row in PATH_GUIDE_ROWS)
    return (*GUIDE_ROWS_BEFORE_GODSTATS[:first_path_row], MAX_FORMLESS,
            *GUIDE_ROWS_BEFORE_GODSTATS[first_path_row:], MIN_FORMLESS, *GUIDE_ROWS_AFTER_GODSTATS)


BASE_LINE_ORDER = _base_line_order()
