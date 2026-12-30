"""A build profile: a guide to follow and the pieces equipped today."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class Profile:
    """One build (e.g. a PvE or PvP set) that draws from the shared inventory.

    guide: how many of each line the build wants (guide row -> count).
    equipped: names of the pieces marked for this build today.
    on_hold: the build is waiting (Summary column "On hold"); no retunes are proposed for it.
    path: the path the player selected (Summary column "Path"), one of lines.PATHS: the main
        weapon's when the two differ. Its Formless lines count as that path's. None when not said:
        validation asks for it when it matters.

    A PvP profile is a profile like any other: its guide is the player's (SKILL.md, "Perfiles PvE
    y PvP"); nothing is derived from another profile.
    """

    name: str
    guide: Mapping[str, int]
    equipped: tuple[str, ...]
    on_hold: bool = False
    path: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "guide", MappingProxyType(dict(self.guide)))
        object.__setattr__(self, "equipped", tuple(self.equipped))

