"""Properties every result of the full verification must satisfy."""
from collections import defaultdict

import pytest

from wwm_planner.domain import (CAPPED, Inventory, Profile, changes, diff, equipped_lines,
                                lines_of)
from wwm_planner.solving import MilpSolver
from wwm_planner.verification import BuildVerifier


# With xdist, one process verifies the sample sheet for all these tests (--dist loadgroup).
pytestmark = pytest.mark.xdist_group("sample_results")


def all_alternatives(results):
    return [(r, a) for r in results.values() for a in r.alternatives]


def test_every_profile_gets_at_least_one_alternative(sample_sheet, results):
    """The other properties loop over the alternatives: with none they would pass on nothing."""
    _, profiles, _ = sample_sheet
    assert sorted(results) == sorted(p.name for p in profiles)
    assert [name for name, result in results.items() if not result.alternatives] == []


def test_eight_pieces_one_per_slot_and_40_lines(sample_sheet, results):
    pieces, profiles, _ = sample_sheet
    equipped = {p.name: p.equipped for p in profiles}
    for r, a in all_alternatives(results):
        assert len({v.piece_name for v in a.selection}) == 8
        assert (sorted(pieces[v.piece_name].slot for v in a.selection)
                == sorted(pieces[name].slot for name in equipped[r.profile_name]))
        assert len(lines_of(a.selection)) == 40


def test_no_alternative_shown_dominates_another(results):
    for r in results.values():
        for a in r.alternatives:
            assert not any(b.score.dominates(a.score) for b in r.alternatives), r.profile_name


def test_guaranteed_changes_never_count_a_retune(sample_sheet, results):
    """Guaranteed changes are counted with every piece as it is (R-VER-04)."""
    pieces, profiles, _ = sample_sheet
    by_name = {p.name: p for p in profiles}
    for r, a in all_alternatives(results):
        profile = by_name[r.profile_name]
        as_they_are = [v.piece_name for v in a.selection]
        assert a.score.guaranteed_changes == changes(equipped_lines(as_they_are, pieces),
                                                     profile.guide, profile.path)


def test_possible_changes_are_never_more_than_guaranteed(results):
    for _, a in all_alternatives(results):
        assert a.score.possible_changes <= a.score.guaranteed_changes


def test_never_worse_than_today(results):
    for r in results.values():
        assert r.best_values["guaranteed_changes"] <= r.current_changes, r.profile_name
        assert r.best_values["possible_changes"] <= r.current_changes, r.profile_name


def test_crit_and_precision_short_is_what_the_alternative_lacks(sample_sheet, results):
    """The guide is never relaxed: a capped line under the guide is counted, not hidden
    (R-VER-05)."""
    pieces, profiles, _ = sample_sheet
    by_name = {p.name: p for p in profiles}
    for r, a in all_alternatives(results):
        difference = diff(lines_of(a.selection), by_name[r.profile_name].guide,
                          by_name[r.profile_name].path)
        assert a.score.crit_precision_short == -sum(
            min(difference.get(row, 0), 0) for row in CAPPED)


def test_every_shared_piece_configured_two_ways_is_a_reported_conflict(verification):
    """A piece has one configuration in the game; when the A alternatives disagree on it, the
    report lists it as a conflict for the player to decide (R-WORK-02)."""
    config = defaultdict(set)
    for r in verification.profiles:
        for v in r.alternatives[0].selection:
            config[v.piece_name].add(v.lines)
    disagreeing = {name for name, lines in config.items() if len(lines) > 1}
    assert {c.piece_name for c in verification.conflicts} == disagreeing


def test_priority_order_does_not_change_any_result(sample_sheet, results):
    """Priority is information, not a lock: solving the profiles in reverse order gives the
    same alternatives for each (R-VER-02). Only the order of the effects listed under a retune
    follows the priority."""
    pieces, profiles, _ = sample_sheet
    reversed_results = BuildVerifier(MilpSolver()).verify(
        Inventory(pieces, tuple(profiles[::-1]))).profiles

    def options(result):
        return [(a.selection, a.score) for a in result.alternatives]

    assert {r.profile_name: options(r) for r in reversed_results} == {
        name: options(r) for name, r in results.items()}


def test_retunes_respect_relay_and_r_line(sample_sheet, results):
    pieces, _, _ = sample_sheet
    for _, a in all_alternatives(results):
        for v in a.retunes:
            piece = pieces[v.piece_name]
            assert not piece.relayed and v.line_number != 1
            assert piece.retuned_line is None or v.line_number == piece.retuned_line


def test_build_on_hold_gets_no_retunes(sample_sheet):
    pieces, profiles, _ = sample_sheet
    on_hold_profiles = [Profile(p.name, p.guide, p.equipped, on_hold=(p.name == "Wings PvP"),
                                path=p.path)
                        for p in profiles]
    res = {r.profile_name: r
           for r in BuildVerifier(MilpSolver()).verify(
               Inventory(pieces, tuple(on_hold_profiles))).profiles}
    assert res["Wings PvP"].alternatives
    assert all(a.retunes == [] for a in res["Wings PvP"].alternatives)


def test_expected_result_rev181(results):
    """Regression on the rev 181 inventory: (today, best possible, best guaranteed) per
    profile, every profile with the whole inventory."""
    expected = {"Jade PvE": (1, 1, 1), "Jade PvP": (1, 0, 1), "Healer PvP": (3, 1, 3),
                "Healer PvE": (2, 1, 2), "Tanque PvE": (4, 2, 4), "Wings PvE": (3, 2, 2),
                "Tanque PvP": (4, 2, 4), "Wings PvP": (3, 2, 3)}
    assert {name: (r.current_changes, r.best_values["possible_changes"],
                   r.best_values["guaranteed_changes"]) for name, r in results.items()} == expected
