"""Properties every result of the full verification must satisfy."""
from collections import defaultdict

from wwm_planner.domain import CAPPED, GODSTATS, Profile, diff, lines_of
from wwm_planner.verification import BuildVerifier


def test_eight_pieces_one_per_slot_and_40_lines(sample_sheet, results):
    pieces, profiles, _ = sample_sheet
    for p in profiles:
        sel = results[p.name].selection
        assert len(sel) == 8
        assert len({v.piece_name for v in sel}) == 8
        assert sorted(pieces[v.piece_name].slot for v in sel) == sorted(pieces[x].slot for x in p.equipped)
        assert len(lines_of(sel, pieces)) == 40


def test_crit_precision_and_godstats_never_missing(sample_sheet, results):
    pieces, profiles, _ = sample_sheet
    for p in profiles:
        d = diff(lines_of(results[p.name].selection, pieces), p.guide)
        for k in CAPPED | {g for g in GODSTATS if p.guide.get(g, 0) > 0}:
            assert d.get(k, 0) >= 0, (p.name, k)


def test_never_worse_than_today(results):
    for r in results.values():
        assert r.best_changes <= r.current_changes, r.profile_name


def test_every_shared_piece_configured_two_ways_is_a_reported_conflict(verification):
    """A piece has one configuration in the game; when proposals disagree on it, the report
    lists it as a conflict for the player to decide (R-WORK-02)."""
    config = defaultdict(set)
    for r in verification.profiles:
        for v in r.selection:
            config[v.piece_name].add(v.lines)
    disagreeing = {name for name, lines in config.items() if len(lines) > 1}
    assert {c.piece_name for c in verification.conflicts} == disagreeing


def test_priority_order_does_not_change_any_result(sample_sheet, results):
    """Priority is information, not a lock: solving the profiles in reverse order gives the
    same result for each (R-VER-02)."""
    pieces, profiles, _ = sample_sheet
    reversed_results = BuildVerifier().verify(pieces, profiles[::-1]).profiles
    assert {r.profile_name: r.selection for r in reversed_results} == {
        name: r.selection for name, r in results.items()}


def test_retunes_respect_relay_and_r_line(sample_sheet, results):
    pieces, _, _ = sample_sheet
    for r in results.values():
        for v in r.retunes:
            pc = pieces[v.piece_name]
            assert not pc.relayed and v.line_number != 1
            assert pc.retuned_line is None or v.line_number == pc.retuned_line


def test_build_on_hold_gets_no_retunes(sample_sheet):
    pieces, profiles, _ = sample_sheet
    on_hold_profiles = [Profile(p.name, p.guide, p.equipped, on_hold=(p.name == "Wings PvP"))
                        for p in profiles]
    res = {r.profile_name: r for r in BuildVerifier().verify(pieces, on_hold_profiles).profiles}
    assert res["Wings PvP"].retunes == []


def test_expected_result_rev181(results):
    """Regression on the rev 181 inventory, every profile solved with the whole inventory.
    Healer PvP reaches 1 and Tanque PvP 2 through flagged outcomes (soft retune rules flag
    instead of excluding)."""
    expected = {"Jade PvE": (1, 1), "Jade PvP": (1, 0), "Healer PvP": (3, 1), "Healer PvE": (2, 1),
                "Tanque PvE": (4, 2), "Wings PvE": (3, 2), "Tanque PvP": (4, 2), "Wings PvP": (3, 2)}
    assert {k: (r.current_changes, r.best_changes) for k, r in results.items()} == expected
