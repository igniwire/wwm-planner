"""Equipment slots and how many of them a build uses."""
from __future__ import annotations

WEAPON_SLOTS: frozenset[str] = frozenset({"Fan", "Umbrella", "Drum", "Spear", "Mo Blade"})
ARMOR_SLOTS: tuple[str, ...] = ("Disc", "Pendant", "Helm", "Chest", "Greaves", "Bracer")
ALL_SLOTS: frozenset[str] = WEAPON_SLOTS | frozenset(ARMOR_SLOTS)

# A build equips one piece in each of 8 slots: 2 weapons and the 6 armor slots.
PIECES_PER_BUILD = 8
WEAPONS_PER_BUILD = 2
