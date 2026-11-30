"""Retune rules, with real cases from the player's history."""
from dataclasses import replace

import pytest

from wwm_planner.domain import ORIGIN_ONLY, PATH_MAX, DataError, Piece
from wwm_planner.retuning import (library_odds, piece_lines_are_valid, piece_variants,
                                  retune_outcomes)


def by_library(piece, line, library):
    return {x for x, libraries in retune_outcomes(piece, line).items() if library in libraries}


# --- General rules ----------------------------------------------------------------------------

def test_line_1_is_never_retuned(sample_sheet):
    pieces, _, _ = sample_sheet
    for pc in pieces.values():
        assert retune_outcomes(pc, 1) == {}
        assert all(v.line_number != 1 for v in piece_variants(pc))


def test_r_on_line_1_is_an_error():
    with pytest.raises(DataError):
        Piece("X", "Disc", ("Max Phys",) * 2 + ("Power", "Crit", "Agility"), retuned_line=1)


def test_relayed_piece_is_never_retuned(sample_sheet):
    pieces, _, _ = sample_sheet
    for pc in pieces.values():
        if pc.relayed:
            assert len(piece_variants(pc)) == 1


def test_with_an_r_line_only_that_line_is_retuned(sample_sheet):
    pieces, _, _ = sample_sheet
    for pc in pieces.values():
        if pc.retuned_line is not None and not pc.relayed:
            assert {v.line_number for v in piece_variants(pc) if v.is_retune} <= {pc.retuned_line}


def test_an_origin_only_line_never_rolls(sample_sheet):
    pieces, _, _ = sample_sheet
    for pc in pieces.values():
        for v in piece_variants(pc):
            if v.is_retune:
                assert v.new_line not in ORIGIN_ONLY


def test_momentum_and_affinity_only_with_bellstrike(sample_sheet):
    pieces, _, _ = sample_sheet
    for pc in pieces.values():
        for v in piece_variants(pc):
            if v.new_line in ("Momentum", "Affinity"):
                assert v.libraries == ("Bellstrike",)


def test_on_weapons_the_path_max_is_formless(sample_sheet):
    pieces, _, _ = sample_sheet
    spear = pieces["Lanza · T"]
    out = retune_outcomes(spear, 5)
    assert "Max Formless" in out
    assert not {"Max Silkbind", "Max Bamboocut", "Max Stonesplit"} & set(out)


# --- Piece limits ---------------------------------------------------------------------------

@pytest.mark.parametrize("slot,lines,ok", [
    ("Disc", ("Max Phys", "Max Phys", "Power", "Crit", "Agility"), True),
    ("Disc", ("Power", "Max Phys", "Power", "Crit", "Agility"), True),          # repeats line 1: valid
    ("Disc", ("Max Phys", "Power", "Crit", "Power", "Agility"), False),         # repeat within 2–5
    ("Helm", ("Power", "Max Phys", "Crit", "Power", "Agility"), False),         # Helm: 2 Power
    ("Helm", ("Max Phys", "Crit", "Agility", "Max Phys", "Power"), False),      # Helm: 2 Max
    ("Chest", ("Power", "Max Phys", "Crit", "Power", "Agility"), False),       # Chest: 2 Power
    ("Disc", ("Power", "Max Phys", "Crit", "Power", "Agility"), True),          # valid on a Disc
    ("Bracer", ("Crit", "Crit", "Power", "Max Phys", "Agility"), True),          # line 1 repeats
    ("Bracer", ("Power", "Crit", "Crit", "Max Phys", "Agility"), False),         # another line repeats
])
def test_piece_limits(slot, lines, ok):
    assert piece_lines_are_valid(list(lines), slot) is ok


def test_two_path_max_never_roll():
    pc = Piece("X", "Bracer", ("Power", "Max Silkbind", "Crit", "Agility", "Vs. Player"), retuned_line=4)
    assert not set(retune_outcomes(pc, 4)) & PATH_MAX


def test_origin_piece_with_two_path_max_is_valid(sample_sheet):
    pieces, _, _ = sample_sheet
    greaves_e = pieces["Greaves E"]  # Crit · Crit · Max Stonesplit · Max Bellstrike · DMG vs Boss
    assert sum(l in PATH_MAX for l in greaves_e.lines) == 2
    for ln in (2, 3, 4, 5):
        assert not set(retune_outcomes(greaves_e, ln)) & PATH_MAX


# --- Real cases (what the in-game preview showed) -------------------------------------------

def test_bracer_e_with_silkbind_only_power(sample_sheet):
    pieces, _, _ = sample_sheet
    assert by_library(pieces["Bracer E"], 3, "Silkbind") == {"Power"}


def test_bracer_htw_with_silkbind_leaves_max_silkbind_crit_power(sample_sheet):
    pieces, _, _ = sample_sheet   # preview from 26/11 plus the 28/11 attempt (Agility)
    assert by_library(pieces["Bracer · H+T+W"], 5, "Silkbind") == {"Max Silkbind", "Crit", "Power"}


def test_colgante_g_with_bellstrike_leaves_momentum_or_crit(sample_sheet):
    pieces, _, _ = sample_sheet   # preview from 27/11
    assert by_library(pieces["Colgante G"], 4, "Bellstrike") == {"Momentum", "Crit"}


def test_disco_f_before_step_38_could_only_roll_max(sample_sheet):
    pieces, _, _ = sample_sheet
    before = replace(pieces["Disco · H"],
                     lines=("Max Phys", "Power", "Max Silkbind", "Crit", "Agility"),
                     excluded_outcomes=frozenset({"Min Phys"}))
    assert by_library(before, 3, "Silkbind") == {"Max Phys"}


def test_colgante_h_cannot_roll_power_or_max(sample_sheet):
    pieces, _, _ = sample_sheet
    unrelayed = replace(pieces["Colgante · H"], relayed=False)
    out = retune_outcomes(unrelayed, 5)
    assert "Power" not in out and "Max Phys" not in out


def test_unknown_history_asks_to_confirm(sample_sheet):
    pieces, _, _ = sample_sheet
    vs = [v for v in piece_variants(pieces["Lanza · T"]) if v.is_retune]
    assert vs and all(v.confirm_in_preview for v in vs)
    vs = [v for v in piece_variants(pieces["Bracer E"]) if v.is_retune]
    assert vs and not any(v.confirm_in_preview for v in vs)


def test_general_max_and_power_limit_is_covered_by_the_distinct_lines_rule():
    """With lines 2 to 5 distinct, a piece never reaches 3 Max or 4 Max plus Power: the only
    limit that really binds is the Helm and Chest one (1 Max and 1 Power)."""
    from itertools import product
    pool = ["Max Phys", "Power", "Crit", "Agility", "Momentum"]
    for lines in product(pool, repeat=5):
        if len(set(lines[1:])) == 4:
            assert lines.count("Max Phys") <= 2
            assert lines.count("Max Phys") + lines.count("Power") <= 3


# --- Library recommendation -----------------------------------------------------------------

def test_library_colgante_g(sample_sheet):
    pieces, _, _ = sample_sheet
    assert library_odds(pieces["Colgante G"], 4, "Momentum") == [("Bellstrike", 1, 2)]


def test_library_bracer_e(sample_sheet):
    pieces, _, _ = sample_sheet
    assert library_odds(pieces["Bracer E"], 3, "Power")[0] == ("Silkbind", 1, 1)


def test_library_bracer_p_silkbind_better_than_bellstrike(sample_sheet):
    """Step 29: Bellstrike has 5 options (Power, Max, Max Bellstrike, Crit, Affinity);
    Silkbind has 4 (Power, Max, Max Silkbind, Crit)."""
    pieces, _, _ = sample_sheet
    odds = dict((lib, (a, n)) for lib, a, n in library_odds(pieces["Bracer P"], 5, "Max Phys"))
    assert odds["Bellstrike"] == (1, 5)
    assert odds["Silkbind"] == (1, 4)


# --- Rules that cannot trigger with today's libraries (checked in isolation) ----------------

def test_no_library_rolls_a_path_min():
    """This is why AtMostOnePathMin never triggers end to end."""
    from wwm_planner.domain import ALL_SLOTS, PATH_MIN
    from wwm_planner.retuning import LIBRARIES
    for library in LIBRARIES:
        for slot in ALL_SLOTS:
            assert not set(library.options(slot)) & PATH_MIN, (library.name, slot)


def test_at_most_one_path_min_rule():
    from wwm_planner.retuning import RetuneCandidate
    from wwm_planner.retuning.rules import AtMostOnePathMin
    pc = Piece("X", "Bracer", ("Power", "Min Silkbind", "Crit", "Agility", "Momentum"))
    assert not AtMostOnePathMin().is_satisfied_by(RetuneCandidate(pc, 4, "Min Bamboocut"))
    assert AtMostOnePathMin().is_satisfied_by(RetuneCandidate(pc, 2, "Min Bamboocut"))


def test_max_phys_and_power_limit_rule():
    from wwm_planner.retuning.rules import MaxPhysAndPowerLimit
    rule = MaxPhysAndPowerLimit()
    assert not rule.is_satisfied_by(("Max Phys", "Max Phys", "Max Phys", "Crit", "Agility"), "Disc")
    assert not rule.is_satisfied_by(("Power", "Max Phys", "Max Phys", "Power", "Agility"), "Disc")
    assert rule.is_satisfied_by(("Max Phys", "Max Phys", "Power", "Crit", "Agility"), "Disc")
