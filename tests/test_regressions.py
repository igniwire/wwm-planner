"""Bugs that happened once and must not come back."""


def test_retune_that_makes_another_profile_worse_is_shown_next_to_the_one_that_does_not():
    """The tie-break bug (28/11): retuning Disc S, which profile Q also uses and needs as it
    is, and switching to Disc U, which nobody uses, both bring P to 0 possible changes. Both
    are shown: Disc S with 1 change added to Q, Disc U with 1 piece moved."""
    from wwm_planner.domain import Piece, Profile
    from wwm_planner.solving import MilpSolver, SelectionRequest
    base = {
        "Fan": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
        "Umbrella": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
        "Pendant": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
        "Helm": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
        "Chest": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
        "Greaves": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
        "Bracer": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    }
    pieces = {s: Piece(s, s, l, relayed=True) for s, l in base.items()}
    disc = ("Max Phys", "Power", "Crit", "Agility", "Min Phys")
    pieces["Disc S"] = Piece("Disc S", "Disc", disc, retuned_line=5)
    pieces["Disc U"] = Piece("Disc U", "Disc", disc, retuned_line=5)

    def guide(extra):
        g = {}
        for l in [l for v in base.values() for l in v] + list(extra):
            g[l] = g.get(l, 0) + 1
        return g
    p = Profile("P", guide(("Max Phys", "Power", "Crit", "Agility", "Momentum")), list(base) + ["Disc S"])
    q = Profile("Q", guide(disc), list(base) + ["Disc S"])        # Q needs the Min
    alternatives = MilpSolver().alternatives(SelectionRequest(p, pieces, other_profiles=(q,)))
    retunes = {(a.retunes[0].piece_name, a.score.changes_added_to_others, a.score.pieces_moved)
               for a in alternatives if a.score.possible_changes == 0}
    assert retunes == {("Disc S", 1, 0), ("Disc U", 0, 1)}


def test_healer_pvp_retunes_bracer_e_which_also_improves_wings(results):
    """28/11 (second version): the tie-break avoided Bracer E because it is shared, even though
    the retune also improves Wings PvP. Step 42 (Bracer E line 3 → Power) must be proposed
    without a flag, next to the option through a flagged outcome (Paraguas · H)."""
    proposed = [[(v.piece_name, v.line_number, v.new_line) for v in a.retunes]
                for a in results["Healer PvP"].alternatives if a.score.flagged_retunes == 0]
    assert [("Bracer E", 3, "Power")] in proposed
