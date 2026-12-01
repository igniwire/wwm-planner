"""Tie-break between selections with exactly the same score."""
from wwm_planner.domain import Piece, Profile
from wwm_planner.solving import MilpSolver, SelectionRequest

MATCHING_BUILD_LINES = {
    "Fan": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Umbrella": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Pendant": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Helm": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
    "Chest": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
    "Greaves": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Bracer": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
}
DISC = "Disc"
NEEDS_A_RETUNE = ("Max Phys", "Power", "Crit", "Agility", "Min Phys")


def test_same_score_prefers_an_outcome_no_soft_rule_flags():
    """Disc B and Disc C are spare copies that reach the guide by retuning line 5 to Momentum.
    Disc B's R-line history is incomplete (a flag that names no outcome, so the score is the
    same); Disc C is chosen and Disc B is counted as an option with the same values."""
    pieces = {slot: Piece(slot, slot, lines, relayed=True)
              for slot, lines in MATCHING_BUILD_LINES.items()}
    pieces["Disc A"] = Piece("Disc A", DISC, NEEDS_A_RETUNE, relayed=True)
    pieces["Disc B"] = Piece("Disc B", DISC, NEEDS_A_RETUNE, retuned_line=5,
                             retune_history_known=False)
    pieces["Disc C"] = Piece("Disc C", DISC, NEEDS_A_RETUNE, retuned_line=5)
    wanted = [line for lines in MATCHING_BUILD_LINES.values() for line in lines]
    guide = {}
    for line in wanted + [*NEEDS_A_RETUNE[:4], "Momentum"]:
        guide[line] = guide.get(line, 0) + 1
    profile = Profile("P", guide, [*pieces][:7] + ["Disc A"])
    alternatives = MilpSolver().alternatives(SelectionRequest(profile, pieces))
    [retuned] = [a for a in alternatives if a.retunes]
    [disc] = retuned.retunes
    assert (disc.piece_name, disc.new_line, disc.flags) == ("Disc C", "Momentum", ())
    assert retuned.same_score_options == 1
