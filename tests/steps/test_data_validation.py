"""Steps for features/data_validation.feature."""
from dataclasses import replace

import pytest
from builders import a_matching_build, a_piece, a_profile
from matching_build import MATCHING_BUILD_LINES
from pytest_bdd import given, parsers, scenarios, then, when

from wwm_planner.domain import (DEFAULT_CATALOG, Catalog, DataError, Inventory,
                                validate_inventory_and_profiles)
from wwm_planner.solving import MilpSolver
from wwm_planner.verification import BuildVerifier

scenarios("../features/data_validation.feature")

LINES = ("Max Phys", "Power", "Crit", "Agility", "Momentum", "Affinity")


@given('a profile "P" that equips eight relayed pieces matching its guide', target_fixture="data")
def a_matching_profile():
    pieces = a_matching_build()
    profile = a_profile("P").wanting(pieces).build()
    return {"pieces": {piece.name: piece for piece in pieces}, "profiles": [profile]}


def change_profile(data, **changes):
    data["profiles"][0] = replace(data["profiles"][0], **changes)


def change_guide(data, row, delta):
    guide = dict(data["profiles"][0].guide)
    guide[row] = guide.get(row, 0) + delta
    change_profile(data, guide=guide)


@given(parsers.parse('the guide of "P" asks for 1 {direction} Power'))
def guide_asks_for_more_or_less_power(data, direction):
    change_guide(data, "Power", 1 if direction == "more" else -1)


@given(parsers.parse('the guide of "P" asks for {count:d} "{row}" instead of {same:d} Power'))
def guide_asks_for_another_row(data, count, row, same):
    change_guide(data, row, count)
    change_guide(data, "Power", -same)


@given(parsers.parse('the piece "{name}" has line {number:d} written "{line}"'))
def piece_has_a_misspelled_line(data, name, number, line):
    piece = data["pieces"][name]
    lines = list(piece.lines)
    lines[number - 1] = line
    data["pieces"][name] = replace(piece, lines=tuple(lines))


@given(parsers.parse('the piece "{name}" has "{outcome}" recorded as retuned out'))
def piece_has_a_misspelled_outcome(data, name, outcome):
    piece = data["pieces"][name]
    data["pieces"][name] = replace(piece, excluded_outcomes=frozenset({outcome}))


def add_spare(data, slot, name):
    data["pieces"][name] = (a_piece(name).in_slot(slot)
                            .with_lines(*MATCHING_BUILD_LINES.get(slot, MATCHING_BUILD_LINES["Fan"]))
                            .relayed().build())


def equipped(data):
    return list(data["profiles"][0].equipped)


@given(parsers.parse('"P" does not equip "{name}"'))
def does_not_equip(data, name):
    change_profile(data, equipped=tuple(n for n in equipped(data) if n != name))


@given(parsers.parse('"P" also equips a spare "{slot}" named "{name}"'))
def also_equips_a_spare(data, slot, name):
    add_spare(data, slot, name)
    change_profile(data, equipped=(*equipped(data), name))


@given(parsers.parse('"P" equips a spare "{slot}" named "{name}" instead of "{replaced}"'))
def equips_a_spare_instead(data, slot, name, replaced):
    add_spare(data, slot, name)
    equips_instead(data, name, replaced)


@given(parsers.parse('"P" equips "{name}" instead of "{replaced}"'))
def equips_instead(data, name, replaced):
    change_profile(data, equipped=tuple(name if n == replaced else n for n in equipped(data)))


@given("no profiles")
def no_profiles(data):
    data["profiles"] = []


def inventory_of(data):
    return Inventory(data["pieces"], tuple(data["profiles"]), data.get("catalog", DEFAULT_CATALOG))


@when("the builds are verified", target_fixture="error")
def the_builds_are_verified(data):
    with pytest.raises(DataError) as error:
        BuildVerifier(MilpSolver()).verify(inventory_of(data))
    return str(error.value)


@when("the builds are verified without errors", target_fixture="verification")
def the_builds_are_verified_without_errors(data):
    return BuildVerifier(MilpSolver()).verify(inventory_of(data))


@then(parsers.parse('"{name}" has {count:d} changes today'))
def has_changes_today(verification, name, count):
    result = next(result for result in verification.profiles if result.profile_name == name)
    assert result.current_changes == count


# --- The catalog ----------------------------------------------------------------------------

def catalog_with(weapons=(), godstats=()):
    return Catalog(DEFAULT_CATALOG.weapons | set(weapons), DEFAULT_CATALOG.godstats | set(godstats))


@given(parsers.parse('the catalog also lists the weapon "{weapon}" and the godstat "{godstat}"'))
def catalog_lists_weapon_and_godstat(data, weapon, godstat):
    data["catalog"] = catalog_with([weapon], [godstat])


@given(parsers.parse('the catalog also lists the weapon "{weapon}"'))
def catalog_lists_weapon(data, weapon):
    data["catalog"] = catalog_with([weapon])


@given("the catalog lists only the template's weapons and godstats")
def catalog_lists_only_the_templates(data):
    data["catalog"] = DEFAULT_CATALOG


@given(parsers.parse('"P" equips a {slot} with "{godstat}" on line 5 instead of the Fan'))
def equips_a_new_weapon_instead_of_the_fan(data, slot, godstat):
    fan = data["pieces"].pop("Fan")
    lines = (*fan.lines[:-1], godstat)
    data["pieces"][slot] = replace(fan, name=slot, slot=slot, lines=lines)
    equips_instead(data, slot, "Fan")
    change_guide(data, fan.lines[-1], -1)
    change_guide(data, godstat, 1)


@when(parsers.parse('a catalog lists the weapon "{weapon}" and the godstat "{godstat}"'),
      target_fixture="error")
def a_catalog_lists(weapon, godstat):
    with pytest.raises(DataError) as error:
        Catalog(frozenset({weapon}), frozenset({godstat}))
    return str(error.value)


@when(parsers.parse('a piece "{name}" is entered in slot "{slot}" with {count:d} lines and R line '
                    '{r_line}'), target_fixture="error")
def a_piece_is_entered(name, slot, count, r_line):
    lines = [LINES[index % len(LINES)] for index in range(count)]
    builder = a_piece(name).in_slot(slot).with_lines(*lines)
    if r_line != "none":
        builder.retuned_on(int(r_line))
    with pytest.raises(DataError) as error:
        validate_inventory_and_profiles({name: builder.build()}, ())
    return str(error.value)


@then(parsers.parse('the verification stops with "{message}"'))
def stops_with(error, message):
    assert error == message


# --- The path of the build ------------------------------------------------------------------

@given(parsers.parse('"P" has no path and its guide asks for 1 "{row}" instead of 1 Power'))
def no_path_and_a_path_row(data, row):
    change_guide(data, row, 1)
    change_guide(data, "Power", -1)


@given(parsers.parse('"P" has no path and its "{name}" has "{line}" on line 5'))
def no_path_and_a_formless_line(data, name, line):
    piece_has_a_misspelled_line(data, name, 5, line)


@given(parsers.parse('"P" selected the path "{path}"'))
def selected_path(data, path):
    change_profile(data, path=path)
