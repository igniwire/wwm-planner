"""Steps for features/line_counting.feature."""
from dataclasses import replace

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


@given("every line moves to the next place, from piece to piece")
def lines_move(build):
    lines = [line for piece in build["pieces"] for line in piece.lines]
    moved = lines[-1:] + lines[:-1]
    size = len(build["pieces"][0].lines)
    before = build["pieces"]
    build["pieces"] = [replace(piece, lines=tuple(moved[index * size:(index + 1) * size]))
                       for index, piece in enumerate(before)]
    assert all(new.lines != old.lines for new, old in zip(build["pieces"], before, strict=True))


@when("the build is verified", target_fixture="result")
def verify(build):
    inventory = (an_inventory().with_pieces(build["pieces"])
                 .with_profiles(build["profile"].build()).build().load())
    [result] = BuildVerifier(MilpSolver()).verify(inventory).profiles
    return result


@then(parsers.re(r"it needs (?P<count>\d+) changes? today"))
def changes_today(result, count):
    assert result.current_changes == int(count)


# --- Formless and the build's path ----------------------------------------------------------

def pieces_with_a_fan_line(line):
    """The matching build, with this line as the Fan's fifth."""
    return [replace(piece, lines=(*piece.lines[:-1], line)) if piece.name == "Fan" else piece
            for piece in a_matching_build()]


def a_build_asking(name, path, asked):
    """Equips the matching build's pieces by name; its guide asks for `asked` on the Fan."""
    return a_profile(name).on_path(path).wanting(pieces_with_a_fan_line(asked))


@given(parsers.parse('a {path} build whose guide asks for 1 "{asked}" and whose Fan has "{has}" there'),
       target_fixture="build")
def a_build_with_a_path(path, asked, has):
    return {"pieces": pieces_with_a_fan_line(has), "profile": a_build_asking("P", path, asked)}


@given("the Fan can still be retuned")
def the_fan_can_be_retuned(build):
    build["pieces"] = [replace(piece, relayed=piece.name != "Fan") for piece in build["pieces"]]


@then(parsers.parse('an alternative retunes the Fan to "{line}" and needs 0 changes'))
def an_alternative_retunes_the_fan(result, line):
    retunes = [[(v.piece_name, v.new_line) for v in a.retunes] for a in result.alternatives
               if a.score.possible_changes == 0]
    assert [("Fan", line)] in retunes


@given(parsers.parse('a {first} build and a {second} build that share a Fan with "{line}", each asking for '
                     "its own path's Max"), target_fixture="shared")
def two_builds_share_a_fan(first, second, line):
    return (an_inventory().with_pieces(pieces_with_a_fan_line(line))
            .with_profiles(*(a_build_asking(path, path, f"Max {path}").build() for path in (first, second)))
            .build().load())


@when("both builds are verified", target_fixture="shared_results")
def verify_both(shared):
    return BuildVerifier(MilpSolver()).verify(shared).profiles


@then("each needs 0 changes today")
def each_needs_none(shared_results):
    assert [result.current_changes for result in shared_results] == [0, 0]


@given("the shared Fan can still be retuned", target_fixture="shared")
def the_shared_fan_can_be_retuned(shared):
    pieces = {**shared.pieces, "Fan": replace(shared.pieces["Fan"], relayed=False)}
    return replace(shared, pieces=pieces)


@then(parsers.parse('retuning the Fan to "{line}" for the {first} build takes the {second} build from '
                    "{before:d} to {after:d} changes"))
def retuning_improves_the_other(shared_results, line, first, second, before, after):
    result = next(result for result in shared_results if result.profile_name == first)
    effects = [a.effects["Fan"] for a in result.alternatives
               if [(v.piece_name, v.new_line) for v in a.retunes] == [("Fan", line)]]
    assert effects
    for [effect] in effects:
        assert (effect.profile_name, effect.changes_before, effect.changes_after) == (second, before, after)


@given(parsers.parse('a {first} build that asks for "{first_line}" and a {second} build that asks for '
                     '"{second_line}" on a shared Fan with "{line}"'), target_fixture="shared")
def two_builds_ask_differently(first, first_line, second, second_line, line):
    return (an_inventory().with_pieces(pieces_with_a_fan_line(line))
            .with_profiles(a_build_asking(first, first, first_line).build(),
                           a_build_asking(second, second, second_line).build())
            .build().load())
