"""Steps for features/alternatives.feature."""
from builders import MATCHING_BUILD_LINES, a_piece
from pytest_bdd import given, parsers, scenarios, then, when

from wwm_planner.domain import Piece, Profile
from wwm_planner.reporting import deviation_labels, format_counts
from wwm_planner.solving import DIMENSIONS
from wwm_planner.verification import BuildVerifier

scenarios("../features/alternatives.feature")

DISC = "Disc"


def split_lines(text):
    return [line.strip() for line in text.split(",")]


def alternative_with(verified, piece_name):
    return next(alternative for alternative in verified.alternatives
                if piece_name in {variant.piece_name for variant in alternative.selection})


@given("seven relayed pieces that match the guide, and a Disc slot", target_fixture="setup")
def seven_matching_pieces():
    pieces = {slot: Piece(slot, slot, lines, relayed=True)
              for slot, lines in MATCHING_BUILD_LINES.items() if slot != DISC}
    return {"pieces": pieces, "equipped": list(pieces), "disc_guide": []}


@given(parsers.parse('the equipped Disc "{name}" with lines "{lines}" that can still retune '
                     'line {line_number:d}'))
def equipped_retunable_disc(setup, name, lines, line_number):
    setup["pieces"][name] = (a_piece(name).in_slot(DISC).with_lines(*split_lines(lines))
                             .retuned_on(line_number).build())
    setup["equipped"].append(name)


@given(parsers.parse('the equipped relayed Disc "{name}" with lines "{lines}"'))
def equipped_relayed_disc(setup, name, lines):
    setup["pieces"][name] = a_piece(name).in_slot(DISC).with_lines(*split_lines(lines)).relayed().build()
    setup["equipped"].append(name)


@given(parsers.parse('a spare relayed Disc "{name}" with lines "{lines}"'))
def spare_relayed_disc(setup, name, lines):
    setup["pieces"][name] = a_piece(name).in_slot(DISC).with_lines(*split_lines(lines)).relayed().build()


@given(parsers.parse('the guide asks for the Disc lines "{lines}"'))
def guide_disc_lines(setup, lines):
    setup["disc_guide"] = split_lines(lines)


@when("the profile is verified", target_fixture="verified")
def verify_the_profile(setup):
    guide = {}
    wanted = [line for slot, lines in MATCHING_BUILD_LINES.items() if slot != DISC
              for line in lines] + setup["disc_guide"]
    for line in wanted:
        guide[line] = guide.get(line, 0) + 1
    profile = Profile("P", guide, tuple(setup["equipped"]))
    [result] = BuildVerifier().verify(setup["pieces"], [profile]).profiles
    return result


@then(parsers.re(r"it shows (?P<count>\d+) alternatives?"))
def shows_alternatives(verified, count):
    assert len(verified.alternatives) == int(count)


@then(parsers.parse('the alternative with "{name}" scores possible {possible:d}, guaranteed '
                    '{guaranteed:d}, moved {moved:d}'))
def alternative_scores(verified, name, possible, guaranteed, moved):
    score = alternative_with(verified, name).score
    assert (score.possible_changes, score.guaranteed_changes, score.pieces_moved) == (
        possible, guaranteed, moved)


@then(parsers.parse('the alternative with "{name}" is labeled "{label}"'))
def alternative_labeled(verified, name, label):
    assert deviation_labels(alternative_with(verified, name)) == [label]


@then(parsers.parse('the alternative with "{name}" has no label'))
def alternative_without_label(verified, name):
    assert deviation_labels(alternative_with(verified, name)) == []


@then(parsers.parse('the alternative with "{name}" misses "{missing}" and has "{extra}" extra'))
def alternative_deviations(verified, name, missing, extra):
    alternative = alternative_with(verified, name)
    assert (format_counts(alternative.missing), format_counts(alternative.extra)) == (
        missing, extra)


@then(parsers.parse('the alternative with "{name}" is the best on every dimension'))
def best_on_every_dimension(verified, name):
    assert alternative_with(verified, name).best_on == DIMENSIONS


@then(parsers.parse("the alternative that equips a spare Disc has {count:d} option with the "
                    "same values"))
def same_values(verified, count):
    [alternative] = [alternative for alternative in verified.alternatives if alternative.swaps]
    assert alternative.same_score_options == count
