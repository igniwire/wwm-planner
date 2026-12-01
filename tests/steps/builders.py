"""Test Data Builders: small synthetic inventories that read like the game.

    pieces = a_matching_build()
    profile = a_profile("P").wanting(pieces).with_line_swapped("Min Phys", "Momentum").build()
    repository = an_inventory().with_pieces(pieces).with_profiles(profile).build()
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from wwm_planner.adapters import MemoryRepository
from wwm_planner.domain import Piece, Profile

# One relayed piece per slot of a build: 2 weapons and the 6 armor slots, with lines that
# respect every piece limit.
MATCHING_BUILD_LINES = {
    "Fan": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Umbrella": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Disc": ("Max Phys", "Power", "Crit", "Agility", "Min Phys"),
    "Pendant": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Helm": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
    "Chest": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
    "Greaves": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Bracer": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
}


def a_matching_build() -> list[Piece]:
    """Eight relayed pieces, one per slot, named after their slot."""
    return [Piece(slot, slot, lines, relayed=True) for slot, lines in MATCHING_BUILD_LINES.items()]


class PieceBuilder:
    def __init__(self, name: str) -> None:
        self._name = name
        self._slot = ""
        self._lines: tuple[str, ...] = ()
        self._relayed = False
        self._retuned_line: int | None = None
        self._excluded: frozenset[str] = frozenset()
        self._history_known = True

    def in_slot(self, slot: str) -> PieceBuilder:
        self._slot = slot
        return self

    def with_lines(self, *lines: str) -> PieceBuilder:
        self._lines = lines
        return self

    def relayed(self) -> PieceBuilder:
        self._relayed = True
        return self

    def retuned_on(self, line_number: int) -> PieceBuilder:
        self._retuned_line = line_number
        return self

    def with_recorded_as_retuned_out(self, *outcomes: str) -> PieceBuilder:
        self._excluded = frozenset(outcomes)
        return self

    def with_incomplete_history(self) -> PieceBuilder:
        self._history_known = False
        return self

    def build(self) -> Piece:
        return Piece(self._name, self._slot, self._lines, relayed=self._relayed,
                     retuned_line=self._retuned_line, excluded_outcomes=self._excluded,
                     retune_history_known=self._history_known)


def a_piece(name: str = "X") -> PieceBuilder:
    return PieceBuilder(name)


class ProfileBuilder:
    def __init__(self, name: str) -> None:
        self._name = name
        self._guide: Counter[str] = Counter()
        self._equipped: list[str] = []
        self._on_hold = False

    def wanting(self, pieces: Iterable[Piece]) -> ProfileBuilder:
        """Equip these pieces and take their lines as the guide (a build at 0 changes)."""
        pieces = list(pieces)
        self._equipped = [piece.name for piece in pieces]
        self._guide = Counter(line for piece in pieces for line in piece.lines)
        return self

    def with_line_swapped(self, has: str, wants: str) -> ProfileBuilder:
        """The guide asks for one `wants` line instead of one `has` line."""
        self._guide[has] -= 1
        self._guide[wants] += 1
        return self

    def on_hold(self) -> ProfileBuilder:
        self._on_hold = True
        return self

    def build(self) -> Profile:
        guide = {line: count for line, count in self._guide.items() if count}
        return Profile(self._name, guide, tuple(self._equipped), on_hold=self._on_hold)


def a_profile(name: str) -> ProfileBuilder:
    return ProfileBuilder(name)


class InventoryBuilder:
    def __init__(self) -> None:
        self._pieces: dict[str, Piece] = {}
        self._profiles: list[Profile] = []

    def with_pieces(self, pieces: Iterable[Piece]) -> InventoryBuilder:
        self._pieces.update({piece.name: piece for piece in pieces})
        return self

    def with_profiles(self, *profiles: Profile) -> InventoryBuilder:
        """Profiles in priority order, highest first."""
        self._profiles.extend(profiles)
        return self

    def build(self) -> MemoryRepository:
        return MemoryRepository(self._pieces, self._profiles)


def an_inventory() -> InventoryBuilder:
    return InventoryBuilder()
