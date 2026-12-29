"""The game's growing lists: which weapons and which godstats exist.

Patches add weapons and godstats, so they are data, not rules. The rules about them stay in code:
a slot that is not one of the 6 armor slots is a weapon (`slots.is_weapon`), and a line that is
not one of the base lines is a godstat (`lines.is_godstat`). The catalog only says which names
exist, so a typo stops the reading instead of becoming a new weapon or godstat.
"""
from __future__ import annotations

from dataclasses import dataclass

from wwm_planner.domain.errors import DataError
from wwm_planner.domain.lines import BASE_GUIDE_ROWS, BASE_LINES, ORIGIN_ONLY_BASE_LINES
from wwm_planner.domain.slots import ARMOR_SLOTS


@dataclass(frozen=True)
class Catalog:
    """weapons: the weapon slots. godstats: the godstat lines (every weapon % is one)."""

    weapons: frozenset[str]
    godstats: frozenset[str]

    def __post_init__(self) -> None:
        object.__setattr__(self, "weapons", frozenset(self.weapons))
        object.__setattr__(self, "godstats", frozenset(self.godstats))
        armor_named_as_weapon = sorted(self.weapons & set(ARMOR_SLOTS))
        if armor_named_as_weapon:
            raise DataError(f"The catalog lists armor slots as weapons: {armor_named_as_weapon}")
        base_named_as_godstat = sorted(self.godstats & (BASE_LINES | BASE_GUIDE_ROWS))
        if base_named_as_godstat:
            raise DataError(f"The catalog lists base lines as godstats: {base_named_as_godstat}")

    @property
    def slots(self) -> frozenset[str]:
        return self.weapons | frozenset(ARMOR_SLOTS)

    @property
    def known_lines(self) -> frozenset[str]:
        """Every line a piece can have (the rows of the sheet's Guides tab)."""
        return BASE_LINES | self.godstats

    @property
    def guide_keys(self) -> frozenset[str]:
        """Every row a guide can have."""
        return BASE_GUIDE_ROWS | self.godstats

    @property
    def origin_only(self) -> frozenset[str]:
        """Lines a retune never rolls: they only come with the piece."""
        return ORIGIN_ONLY_BASE_LINES | self.godstats

    def check_slot(self, piece_name: str, slot: str) -> None:
        """Raise DataError when the slot is not a known one."""
        if slot not in self.slots:
            raise DataError(f"{piece_name}: unknown slot '{slot}' "
                            f"(valid slots: {', '.join(sorted(self.slots))})")


# The template's lists, for a sheet without a Catalog tab (a test keeps them equal).
DEFAULT_CATALOG = Catalog(
    weapons=frozenset({"Fan", "Umbrella", "Drum", "Spear", "Mo Blade", "Sword", "Dual Blades",
                       "Rope Dart", "Heng Blade", "Dual Spears", "Gauntlets"}),
    godstats=frozenset({"All Martial", "All Mystic", "Single-Target Mystic", "Area Mystic",
                        "DMG vs Boss", "Vs. Player", "Fan %", "Umbrella %", "Mo Blade %",
                        "Art of Drum", "Art of Sword DMG Boost"}))
