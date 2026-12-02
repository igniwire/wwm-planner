"""Steps for features/line_counting.feature."""
from builders import a_matching_build, a_profile, an_inventory
from pytest_bdd import given, parsers, scenarios, then, when

from wwm_planner.solving import MilpSolver
from wwm_planner.verification import BuildVerifier

scenarios("../features/line_counting.feature")


@given("a build whose 8 pieces match its guide", target_fixture="build")
def a_build_matching_its_guide():
    pieces = a_matching_build()
    return {"pieces": pieces, "profile": a_profile("P").wanting(pieces)}


@given(parsers.parse("the guide asks for 1 {wanted} instead of 1 {current}"))
def guide_swaps_one_line(build, wanted, current):
    build["profile"].with_line_swapped(has=current, wants=wanted)


@when("the build is verified", target_fixture="result")
def verify(build):
    inventory = (an_inventory().with_pieces(build["pieces"])
                 .with_profiles(build["profile"].build()).build().load())
    [result] = BuildVerifier(MilpSolver()).verify(inventory).profiles
    return result


@then(parsers.re(r"it needs (?P<count>\d+) changes? today"))
def changes_today(result, count):
    assert result.current_changes == int(count)
