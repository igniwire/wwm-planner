"""In-memory repository, for tests."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from wwm_planner.adapters.repository import InventoryRepository
from wwm_planner.domain.inventory import Inventory
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile


class MemoryRepository(InventoryRepository):
    def __init__(self, pieces: Mapping[str, Piece], profiles: Sequence[Profile]) -> None:
        self._inventory = Inventory(pieces, tuple(profiles))

    def load(self) -> Inventory:
        return self._inventory
