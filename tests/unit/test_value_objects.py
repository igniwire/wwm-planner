"""Catalog, Profile and Inventory are value objects: built from any collection (the sheet reader
gives lists, tuples and dicts), they hold immutable ones, so a change to what they were built
from does not reach them, and two built from the same names are equal."""
from types import MappingProxyType

import pytest

from wwm_planner.domain import Catalog, Inventory, Profile


def test_a_catalog_built_from_lists_holds_the_same_names_as_sets():
    catalog = Catalog(("Sword", "Fan"), ["Art of Sword DMG Boost"])
    assert type(catalog.weapons) is frozenset and type(catalog.godstats) is frozenset
    assert catalog == Catalog(frozenset({"Fan", "Sword"}), frozenset({"Art of Sword DMG Boost"}))
    assert hash(catalog) == hash(Catalog(["Fan", "Sword", "Fan"], ("Art of Sword DMG Boost",)))


def test_a_profile_keeps_its_own_read_only_copy_of_the_guide_and_the_pieces():
    guide, equipped = {"Crit": 8}, ["Disc", "Helm"]
    profile = Profile("PvE", guide, equipped)
    guide["Crit"], equipped[0] = 9, "Pendant"
    assert type(profile.guide) is MappingProxyType and dict(profile.guide) == {"Crit": 8}
    assert profile.equipped == ("Disc", "Helm")
    with pytest.raises(TypeError):
        profile.guide["Crit"] = 7


def test_an_inventory_keeps_its_own_read_only_copy_of_the_pieces_and_the_profiles():
    profile = Profile("PvE", {"Crit": 8}, ())
    pieces, profiles = {}, [profile]
    inventory = Inventory(pieces, profiles)
    pieces["Disc"], profiles[0] = None, None
    assert type(inventory.pieces) is MappingProxyType and dict(inventory.pieces) == {}
    assert inventory.profiles == (profile,)
