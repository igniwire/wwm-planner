"""Tie-break between options with the same change count."""
from wwm_planner.domain import Piece, Profile
from wwm_planner.solving import MilpSolver, SelectionRequest

BASE = {
    "Fan": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Umbrella": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Pendant": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Helm": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
    "Chest": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
    "Greaves": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    "Bracer": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
}
DISC = ("Max Phys", "Power", "Crit", "Agility", "Min Phys")


def test_same_changes_prefers_an_outcome_no_soft_rule_flags():
    """Disc A (equipped) and Disc B both reach 0 changes by retuning line 5 to Momentum, but
    Disc A's history records Momentum as already retuned out. Disc B is preferred even though
    it has to be equipped."""
    pieces = {slot: Piece(slot, slot, lines, relayed=True) for slot, lines in BASE.items()}
    pieces["Disc A"] = Piece("Disc A", "Disc", DISC, retuned_line=5,
                             excluded_outcomes=frozenset({"Momentum"}))
    pieces["Disc B"] = Piece("Disc B", "Disc", DISC, retuned_line=5)
    guide = {}
    for line in [line for lines in BASE.values() for line in lines] + [*DISC[:4], "Momentum"]:
        guide[line] = guide.get(line, 0) + 1
    profile = Profile("P", guide, list(BASE) + ["Disc A"])
    selection = MilpSolver().solve(SelectionRequest(profile, pieces))
    disc = next(variant for variant in selection if variant.piece_name.startswith("Disc"))
    assert (disc.piece_name, disc.new_line, disc.flags) == ("Disc B", "Momentum", ())
