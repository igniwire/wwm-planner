"""Report texts that depend only on a number."""
import pytest

from wwm_planner.reporting import same_score_text


@pytest.mark.parametrize(("count", "text"), [
    (1, "+1 option with the same values"),
    (2, "+2 options with the same values"),
    (9, "+9 options with the same values"),
    (10, "+more than 9 options with the same values"),
])
def test_same_score_text_counts_up_to_nine(count, text):
    assert same_score_text(count) == text
