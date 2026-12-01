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


def test_a_shared_piece_has_a_single_configuration(results):
    config = defaultdict(set)
    for r in results.values():
        for v in r.selection:
            config[v.piece_name].add(v.lines)
    assert all(len(c) == 1 for c in config.values()), {k: c for k, c in config.items() if len(c) > 1}


def test_lower_priority_does_not_change_higher_priority_pieces(sample_sheet, results):
    _, profiles, _ = sample_sheet
    locked = {}
    for p in profiles:
        for v in results[p.name].selection:
            if v.piece_name in locked:
                assert v.lines == locked[v.piece_name], (p.name, v.piece_name)
            else:
                locked[v.piece_name] = v.lines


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
    res = {r.profile_name: r for r in BuildVerifier().verify(pieces, on_hold_profiles)}
    own_retunes = [v for v in res["Wings PvP"].retunes
                   if all(v not in res[q].selection for q in res if q != "Wings PvP")]
    assert own_retunes == []


def test_expected_result_rev181(results):
    """Regression on the rev 181 inventory. Since soft retune rules flag instead of excluding,
    Healer PvP reaches 1 through a flagged outcome (Paraguas · H line 5 → Power, already in line
    2) and Tanque PvP reaches 2 through the priority locks; both change again when locks go."""
    expected = {"Jade PvE": (1, 1), "Jade PvP": (1, 0), "Healer PvP": (3, 1), "Healer PvE": (2, 1),
                "Tanque PvE": (4, 2), "Wings PvE": (3, 2), "Tanque PvP": (4, 2), "Wings PvP": (3, 2)}
    assert {k: (r.current_changes, r.best_changes) for k, r in results.items()} == expected
