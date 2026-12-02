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
    on_hold: the build is waiting; no retunes are proposed for it.
    guide_derived_from: the PvE profile whose guide this PvP guide was derived from (pvp_guide),
        or None when the player wrote the guide; the player should confirm a derived guide.
    """

    name: str
    guide: Mapping[str, int]
    equipped: tuple[str, ...]
    on_hold: bool = False
    guide_derived_from: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "guide", MappingProxyType(dict(self.guide)))
        object.__setattr__(self, "equipped", tuple(self.equipped))


def pvp_guide(pve_guide: Mapping[str, int]) -> dict[str, int]:
    """The PvP guide of a build: its PvE guide with Vs. Player instead of DMG vs Boss (SKILL.md,
    "Perfiles PvE y PvP")."""
    guide = dict(pve_guide)
    guide["Vs. Player"] = guide.pop("DMG vs Boss", 0) + guide.get("Vs. Player", 0)
    return {row: count for row, count in guide.items() if count}
