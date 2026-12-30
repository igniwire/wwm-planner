"""Bugs that happened once and must not come back."""
from collections import Counter

import pytest
from matching_build import DISC, MATCHING_BUILD_LINES

from wwm_planner.domain import Piece, Profile
from wwm_planner.solving import MilpSolver, SelectionRequest


def test_retune_that_makes_another_profile_worse_is_shown_next_to_the_one_that_does_not():
    """The tie-break bug (28/11): retuning Disc S, which profile Q also uses and needs as it
    is, and switching to Disc U, which nobody uses, both bring P to 0 possible changes. Both
    are shown: Disc S with 1 change added to Q, Disc U with 1 piece moved."""
    pieces = {slot: Piece(slot, slot, lines, relayed=True)
              for slot, lines in MATCHING_BUILD_LINES.items() if slot != DISC}
    others = list(pieces)
    lines_of_the_others = [line for name in others for line in pieces[name].lines]
    disc = MATCHING_BUILD_LINES[DISC]
    pieces["Disc S"] = Piece("Disc S", "Disc", disc, retuned_line=5)
    pieces["Disc U"] = Piece("Disc U", "Disc", disc, retuned_line=5)

    def a_profile(name, disc_lines):
        return Profile(name, Counter([*lines_of_the_others, *disc_lines]), [*others, "Disc S"])

    p = a_profile("P", ("Max Phys", "Power", "Crit", "Agility", "Momentum"))
    q = a_profile("Q", disc)        # Q needs the Min
    alternatives = MilpSolver().alternatives(SelectionRequest(p, pieces, other_profiles=(q,)))
    retunes = {(a.retunes[0].piece_name, a.score.changes_added_to_others, a.score.pieces_moved)
               for a in alternatives if a.score.possible_changes == 0}
    assert retunes == {("Disc S", 1, 0), ("Disc U", 0, 1)}


@pytest.mark.xdist_group("sample_results")
def test_healer_pvp_retunes_bracer_e_which_also_improves_wings(results):
    """28/11 (second version): the tie-break avoided Bracer E because it is shared, even though
    the retune also improves Wings PvP. Step 42 (Bracer E line 3 → Power) must be proposed
    without a flag, next to the option through a flagged outcome (Paraguas · H)."""
    proposed = [[(v.piece_name, v.line_number, v.new_line) for v in a.retunes]
                for a in results["Healer PvP"].alternatives if a.score.flagged_retunes == 0]
    assert [("Bracer E", 3, "Power")] in proposed
