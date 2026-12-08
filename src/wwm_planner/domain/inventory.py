"""Everything a verification needs: the shared pieces and the profiles in priority order."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from wwm_planner.domain.catalog import DEFAULT_CATALOG, Catalog
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile


@dataclass(frozen=True)
class Inventory:
    """pieces: piece name -> piece. profiles: highest priority first. catalog: the weapons and
    godstats the pieces and guides may name."""

    pieces: Mapping[str, Piece]
    profiles: tuple[Profile, ...]
    catalog: Catalog = DEFAULT_CATALOG

    def __post_init__(self) -> None:
        object.__setattr__(self, "pieces", MappingProxyType(dict(self.pieces)))
        object.__setattr__(self, "profiles", tuple(self.profiles))
