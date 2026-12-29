"""Steps for features/priority_and_shared_pieces.feature."""
from builders import a_piece, a_profile
from matching_build import DISC, MATCHING_BUILD_LINES
from pytest_bdd import given, parsers, scenarios, then, when

from wwm_planner.domain import Inventory, Piece
from wwm_planner.reporting import ReportPresenter
from wwm_planner.solving import MilpSolver
from wwm_planner.verification import BuildVerifier

scenarios("../features/priority_and_shared_pieces.feature")

DISC_LINE_FIVE = 5


def build_pieces():
    """Seven relayed pieces and a Disc whose line 5 (Min Phys) can still be retuned."""
    pieces = [Piece(slot, slot, lines, relayed=True)
              for slot, lines in MATCHING_BUILD_LINES.items() if slot != DISC]
    disc = (a_piece(DISC).in_slot(DISC).with_lines(*MATCHING_BUILD_LINES[DISC])
            .retuned_on(DISC_LINE_FIVE).build())
    return [*pieces, disc]


def names(text):
    return [name.strip() for name in text.split(",")]


def verify(builds, order):
    pieces = {piece.name: piece for piece in builds["pieces"]}
    profiles = [builds["profiles"][name].build() for name in order]
    return BuildVerifier(MilpSolver()).verify(Inventory(pieces, tuple(profiles)))


def disc_of(alternative):
    return next(variant for variant in alternative.selection if variant.piece_name == DISC)


@given("two builds that share every piece, a Disc that can still retune line 5",
      target_fixture="builds")
def two_builds_sharing_pieces():
    pieces = build_pieces()
    return {"pieces": pieces, "order": ["Damage", "Support"],
            "profiles": {"Damage": a_profile("Damage").wanting(pieces),
                         "Support": a_profile("Support").wanting(pieces)}}


@given(parsers.parse('"{name}" wants {wanted} on the Disc instead of Min Phys'))
def wants_instead_of_min_phys(builds, name, wanted):
    builds["profiles"][name].with_line_swapped(has="Min Phys", wants=wanted)


@given(parsers.parse('"{name}" wants the Disc as it is'))
def wants_the_disc_as_it_is(builds, name):
    """The build's guide already matches the Disc as it is."""


@given(parsers.parse('"{name}" wants {wanted} on the Disc'))
def wants_on_the_disc(builds, name, wanted):
    if wanted != "Min Phys":
        builds["profiles"][name].with_line_swapped(has="Min Phys", wants=wanted)


@given(parsers.parse('"{name}" is on hold'))
def is_on_hold(builds, name):
    builds["profiles"][name].on_hold()


@given(parsers.parse('the priority is "{order}"'))
def the_priority_is(builds, order):
    builds["order"] = names(order)


@when("the builds are verified", target_fixture="verified")
def the_builds_are_verified(builds):
    verification = verify(builds, builds["order"])
    return {"results": {r.profile_name: r for r in verification.profiles},
            "report": ReportPresenter().render(verification)}


@when(parsers.parse('the builds are verified in the order "{first}" and in the order "{second}"'),
      target_fixture="both_orders")
def verified_in_two_orders(builds, first, second):
    return [{r.profile_name: [(a.selection, a.score) for a in r.alternatives]
             for r in verify(builds, names(order)).profiles}
            for order in (first, second)]


@then(parsers.parse('an alternative of "{name}" retunes the Disc line 5 to {outcome} and needs '
                    '{count:d} possible changes'))
def retunes_the_disc(verified, name, outcome, count):
    assert any((disc_of(a).line_number, disc_of(a).new_line, a.score.possible_changes)
               == (DISC_LINE_FIVE, outcome, count)
               for a in verified["results"][name].alternatives)


@then(parsers.parse('"{name}" keeps the Disc as it is and needs {count:d} possible changes'))
def keeps_the_disc(verified, name, count):
    [alternative] = verified["results"][name].alternatives
    assert not disc_of(alternative).is_retune
    assert alternative.score.possible_changes == count


@then(parsers.parse('the report says "{effect}" under the Disc retune'))
def report_states_the_effect(verified, effect):
    lines = verified["report"].splitlines()
    retune = next(index for index, line in enumerate(lines)
                  if line.strip().startswith(f"retune {DISC}:"))
    assert lines[retune + 1].strip() == effect


@then(parsers.parse('the report lists the conflict "{conflict}"'))
def report_lists_the_conflict(verified, conflict):
    lines = [line.strip() for line in verified["report"].splitlines()]
    heading = lines.index("## Shared-piece conflicts between the A alternatives "
                          "(the player decides)")
    assert conflict in lines[heading + 1:]


@then("every profile gets the same proposal both times")
def same_proposal_in_both_orders(both_orders):
    first, second = both_orders
    assert first == second


@then(parsers.parse('no alternative of "{name}" retunes and the best needs {count:d} possible '
                    'change'))
def proposes_no_retune(verified, name, count):
    result = verified["results"][name]
    assert result.alternatives
    assert all(a.retunes == [] for a in result.alternatives)
    assert result.best_values["possible_changes"] == count


def report_header(verified, name):
    return next(line for line in verified["report"].splitlines()
                if line.startswith("## ") and f" {name}: today" in line)


@then(parsers.parse('the report header of "{name}" ends with "{text}"'))
def header_ends_with(verified, name, text):
    assert report_header(verified, name).endswith(f" · {text}")


@then(parsers.parse('the report header of "{name}" does not mention a hold'))
def header_mentions_no_hold(verified, name):
    assert "on hold" not in report_header(verified, name)
