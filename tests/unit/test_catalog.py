"""Catalog is a value object: built from any list of names (the sheet reader gives tuples), it
holds frozensets, so two catalogs with the same names are equal and can be hashed."""
from wwm_planner.domain import Catalog


def test_a_catalog_built_from_lists_holds_the_same_names_as_sets():
    catalog = Catalog(("Sword", "Fan"), ["Art of Sword DMG Boost"])
    assert type(catalog.weapons) is frozenset and type(catalog.godstats) is frozenset
    assert catalog == Catalog(frozenset({"Fan", "Sword"}), frozenset({"Art of Sword DMG Boost"}))
    assert hash(catalog) == hash(Catalog(["Fan", "Sword", "Fan"], ("Art of Sword DMG Boost",)))
