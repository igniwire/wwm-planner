"""Steps for features/alternatives.feature."""
from disc_build_steps import use_disc_build_steps
from pytest_bdd import parsers, scenarios, then

from wwm_planner.reporting import deviation_labels, format_counts
from wwm_planner.solving import DIMENSIONS

scenarios("../features/alternatives.feature")
use_disc_build_steps()


def alternative_with(verified, piece_name):
    return next(alternative for alternative in verified.alternatives
                if piece_name in {variant.piece_name for variant in alternative.selection})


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
