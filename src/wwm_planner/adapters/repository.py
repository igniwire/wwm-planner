"""Where the inventory comes from (Repository)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from wwm_planner.domain.inventory import Inventory


class InventoryRepository(ABC):
    @abstractmethod
    def load(self) -> Inventory:
        """The pieces and the profiles in priority order.

        Raises DataError when the source cannot be read as an inventory."""
