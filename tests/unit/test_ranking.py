"""Which alternatives are shown, in which order, and what each is best on."""
from wwm_planner.solving import DIMENSIONS, MAX_ALTERNATIVES, Alternative, AlternativeScore
from wwm_planner.solving import rank_alternatives


def an_alternative(*values):
    return Alternative((), AlternativeScore(*values), {}, {})


def test_the_best_on_each_dimension_comes_first_in_table_order():
    worst_guaranteed = an_alternative(3, 0, 1, 1, 1, 1, 1)
    best_guaranteed = an_alternative(0, 3, 0, 0, 0, 0, 0)
    ranked = rank_alternatives([worst_guaranteed, best_guaranteed])
    assert [a.score for a in ranked.shown] == [best_guaranteed.score, worst_guaranteed.score]
    assert ranked.shown[0].best_on == ("guaranteed_changes", "pieces_moved",
                                       "godstat_lines_lost", "crit_precision_short",
                                       "changes_added_to_others", "flagged_retunes")
    assert ranked.shown[1].best_on == ("possible_changes",)


def test_the_rest_follow_by_possible_changes():
    leader = an_alternative(0, 0, 9, 9, 9, 9, 9)
    others = [an_alternative(9, 0, 0, 0, 0, 0, 0)] + [
        an_alternative(1, possible, 1, 1, 1, 1, 1) for possible in (5, 2, 4)]
    ranked = rank_alternatives([leader, *others])
    assert [a.score.possible_changes for a in ranked.shown[2:]] == [2, 4, 5]


def test_more_bests_than_fit_name_the_dimensions_left_out():
    """Seven alternatives, each the best on one dimension: five are shown, and the last two
    dimensions say their best did not fit."""
    alternatives = []
    for best in range(len(DIMENSIONS)):
        values = [5] * len(DIMENSIONS)
        values[best] = 0
        alternatives.append(an_alternative(*values))
    ranked = rank_alternatives(alternatives)
    assert len(ranked.shown) == MAX_ALTERNATIVES
    assert ranked.best_not_shown == DIMENSIONS[MAX_ALTERNATIVES:]
    assert dict(ranked.best_values) == {dimension: 0 for dimension in DIMENSIONS}
