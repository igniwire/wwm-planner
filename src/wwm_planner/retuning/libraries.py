"""Retune libraries: each one knows what it can roll (Strategy)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from wwm_planner.domain.slots import WEAPON_SLOTS


class Library(ABC):
    """A retune library: the set of lines it can roll on a piece."""

    name: str

    @abstractmethod
    def options(self, slot: str) -> tuple[str, ...]:
        """What this library can roll on a piece in that slot."""


class Bellstrike(Library):
    name = "Bellstrike"

    def options(self, slot: str) -> tuple[str, ...]:
        return ("Power", "Momentum", "Max Phys", "Max Bellstrike", "Crit", "Affinity")


class PathLibrary(Library):
    """A library whose path Max is its own on armor and Max Formless on weapons."""

    def options(self, slot: str) -> tuple[str, ...]:
        path_max = "Max Formless" if slot in WEAPON_SLOTS else f"Max {self.name}"
        return ("Power", "Agility", "Min Phys", "Max Phys", path_max, "Crit")


class Silkbind(PathLibrary):
    name = "Silkbind"


class Bamboocut(PathLibrary):
    name = "Bamboocut"


class Stonesplit(PathLibrary):
    name = "Stonesplit"


# All libraries, in the order used to break ties between equally good odds.
LIBRARIES: tuple[Library, ...] = (Bellstrike(), Silkbind(), Bamboocut(), Stonesplit())
LIBRARY_NAMES: tuple[str, ...] = tuple(library.name for library in LIBRARIES)
