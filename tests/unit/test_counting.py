"""diff and changes on their own (SKILL.md, «Cómo se cuenta»): a change swaps one extra line for
one missing line. A full build has as many extra lines as missing ones; when the totals differ
(a build or a guide short of 40 lines), the changes are the larger total."""
from wwm_planner.domain.counting import changes, diff


def test_diff_lists_only_the_rows_that_differ():
    guide = {"Crit": 2, "Power": 1, "Agility": 0}
    assert diff(["Crit", "Crit", "Momentum"], guide, None) == {"Power": -1, "Momentum": 1}


def test_changes_are_the_larger_of_the_extra_and_the_missing_lines():
    assert changes(["Crit", "Crit"], {"Crit": 1}, None) == 1
    assert changes(["Crit"], {"Crit": 1, "Power": 2}, None) == 2
    assert changes(["Crit", "Momentum"], {"Crit": 1, "Power": 1}, None) == 1
