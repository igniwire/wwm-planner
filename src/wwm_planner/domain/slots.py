"""Equipment slots and how many of them a build uses."""
from __future__ import annotations

# The 6 armor slots are fixed by the game; the weapons are the catalog's (domain/catalog.py).
ARMOR_SLOTS: tuple[str, ...] = ("Disc", "Pendant", "Helm", "Chest", "Greaves", "Bracer")

# A build equips one piece in each of 8 slots: 2 weapons and the 6 armor slots.
PIECES_PER_BUILD = 8
WEAPONS_PER_BUILD = 2


def is_weapon(slot: str) -> bool:
    """Every slot that is not armor. Only meaningful for a known slot (Catalog.check_slot)."""
    return slot not in ARMOR_SLOTS
