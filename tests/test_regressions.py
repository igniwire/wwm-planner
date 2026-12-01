"""Bugs that happened once and must not come back."""


def test_tie_break_does_not_retune_other_profiles_pieces(sample_sheet, results):
    """28/11: with the same change count, the first version retuned Pechera · W (from Wings)
    for Tanque PvE and dragged changes into other profiles. If an equally good option uses a
    piece nobody else uses, it must pick that one."""
    _, profiles, _ = sample_sheet
    tank = results["Tanque PvE"]
    retuned = {v.piece_name for v in tank.retunes}
    assert "Pechera · W" not in retuned
    assert "Colgante G" in retuned
    assert tank.best_changes == 2


def test_reader_derives_pvp_guides(sample_sheet):
    """The PvP columns of the Guías tab are formulas: with no cached value they are derived
    from the PvE ones."""
    _, profiles, _ = sample_sheet
    g = {p.name: p.guide for p in profiles}
    assert g["Jade PvP"]["Vs. Player"] == 2 and "DMG vs Boss" not in g["Jade PvP"]
    assert sum(g["Tanque PvP"].values()) == 40
    assert g["Healer PvP"]["Vs. Player"] == 2


def test_reader_r_line_history(sample_sheet):
    pieces, _, _ = sample_sheet
    assert pieces["Bracer E"].excluded_outcomes == {"Max Silkbind", "Min Phys"}
    assert pieces["Bracer E"].retune_history_known
    assert not pieces["Lanza · T"].retune_history_known
    assert pieces["Greaves · J PvP"].relayed and pieces["Colgante · H"].relayed


def test_tie_break_built_case():
    """A case where the tie-break bug does change the result: retune Disc S, which profile Q
    also uses (and would get worse), or switch to Disc U, which nobody uses, and retune that
    one. Both leave profile P at 0 changes; it must pick Disc U so Q does not get worse."""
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
    sel = MilpSolver().solve(SelectionRequest(p, pieces, other_profiles=(q,)))
    d = [v for v in sel if v.piece_name.startswith("Disc")][0]
    assert d.piece_name == "Disc U" and d.new_line == "Momentum"
    # If the retune did not make Q worse, there would be no reason to switch discs.
    q_ok = Profile("Q", guide(("Max Phys", "Power", "Crit", "Agility", "Momentum")), list(base) + ["Disc S"])
    sel = MilpSolver().solve(SelectionRequest(p, pieces, other_profiles=(q_ok,)))
    assert [v for v in sel if v.piece_name.startswith("Disc")][0].piece_name == "Disc S"


def test_healer_pvp_retunes_bracer_e_which_also_improves_wings(results):
    """28/11 (second version): the tie-break avoided Bracer E because it is shared, even though
    the retune also improves Wings PvP. It must propose step 42 and nothing else."""
    hp = results["Healer PvP"]
    assert hp.best_changes == 2
    assert hp.swaps == ()
    assert [(v.piece_name, v.new_line) for v in hp.retunes] == [("Bracer E", "Power")]


def test_same_changes_prefers_equipping_another_piece_over_retuning():
    """Retunes spend resources and cannot be undone: when equipping another piece reaches the
    same change count as a retune, equip the piece. Here retuning Disc A line 5 to Momentum and
    equipping Disc B both leave 0 changes."""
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
    pieces["Disc A"] = Piece("Disc A", "Disc", ("Max Phys", "Power", "Crit", "Agility", "Min Phys"))
    disc_b = ("Max Phys", "Power", "Crit", "Agility", "Momentum")
    pieces["Disc B"] = Piece("Disc B", "Disc", disc_b, relayed=True)
    guide = {}
    for line in [l for lines in base.values() for l in lines] + list(disc_b):
        guide[line] = guide.get(line, 0) + 1
    profile = Profile("P", guide, list(base) + ["Disc A"])
    selection = MilpSolver().solve(SelectionRequest(profile, pieces))
    disc = [v for v in selection if v.piece_name.startswith("Disc")][0]
    assert disc.piece_name == "Disc B" and not disc.is_retune


def test_retune_that_makes_a_lower_priority_profile_worse_is_reported():
    """SKILL.md (owner decision 2026-11-30): a shared piece is retuned when it improves the
    higher-priority profile; whether a lower-priority profile may get worse is the player's
    call. Disc S is the only disc: retuning it brings P (higher priority) to 0 changes but takes
    away the Min Phys that Q needs. The retune is proposed, Q is reported as made worse, the
    alternative without it is shown, and Q is computed assuming the retune is done."""
    from wwm_planner.reporting import ReportPresenter
    from wwm_planner.verification import BuildVerifier
    from wwm_planner.domain import Piece, Profile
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

    def guide(extra):
        g = {}
        for l in [l for v in base.values() for l in v] + list(extra):
            g[l] = g.get(l, 0) + 1
        return g
    equipped = list(base) + ["Disc S"]
    p = Profile("P", guide(("Max Phys", "Power", "Crit", "Agility", "Momentum")), equipped)
    q = Profile("Q", guide(disc), equipped)
    result_p, result_q = BuildVerifier().verify(pieces, [p, q])
    assert result_p.best_changes == 0
    assert [v.piece_name for v in result_p.retunes] == ["Disc S"]
    worse = result_p.made_worse["Disc S"]
    assert [(w.profile_name, w.changes_before, w.changes_after) for w in worse] == [("Q", 0, 1)]
    assert result_p.changes_without_making_others_worse == 1
    assert result_q.best_changes == 1      # computed with Disc S already retuned
    text = ReportPresenter().render([result_p, result_q])
    assert "makes Q worse (0 → 1): player decides" in text
    assert "without making lower-priority profiles worse: 1" in text


def test_lower_priority_profile_cannot_retune_a_piece_a_higher_one_kept():
    """The reverse order: Q (higher priority) keeps Disc S as it is, so P (lower priority)
    cannot retune it, even though the retune would bring P to 0 changes."""
    from wwm_planner.verification import BuildVerifier
    from wwm_planner.domain import Piece, Profile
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

    def guide(extra):
        g = {}
        for l in [l for v in base.values() for l in v] + list(extra):
            g[l] = g.get(l, 0) + 1
        return g
    equipped = list(base) + ["Disc S"]
    p = Profile("P", guide(("Max Phys", "Power", "Crit", "Agility", "Momentum")), equipped)
    q = Profile("Q", guide(disc), equipped)
    result_q, result_p = BuildVerifier().verify(pieces, [q, p])
    assert result_q.retunes == [] and result_q.made_worse == {}
    assert result_p.retunes == [] and result_p.best_changes == 1


def test_report_counts_are_sorted_like_the_resumen_tab():
    """The report's missing/extra used to print in a random order (from a set)."""
    from wwm_planner.reporting import format_counts
    counts = {"All Mystic": 1, "Agility": 2, "Max Formless / Max Stonesplit": 1}
    assert format_counts(counts) == "2 Agility, 1 All Mystic, 1 Max Formless / Max Stonesplit"
    assert format_counts({}) == ""


def test_reader_accepts_the_blank_template_profile_header(tmp_path):
    """30/11: the blank template's Resumen header is "Perfil (en orden de prioridad)" and the
    reader only accepted "Perfil", so a sheet made from the template could not be read."""
    import os
    import openpyxl
    from conftest import FIXTURE
    from wwm_planner.adapters import XlsxRepository
    wb = openpyxl.load_workbook(FIXTURE)
    ws = wb["Resumen"]
    header_row = next(row for row in range(1, 20) if ws.cell(row, 1).value == "Perfil")
    ws.cell(header_row, 1).value = "Perfil (en orden de prioridad)"
    path = os.path.join(tmp_path, "template_header.xlsx"); wb.save(path)
    assert XlsxRepository(path).load().profiles[0].name == "Jade PvE"


def test_reader_does_not_take_a_title_for_the_profile_header(tmp_path):
    """Only "Perfil" alone or followed by a note counts; a title such as "Perfiles" does not."""
    import os
    import openpyxl
    from conftest import FIXTURE
    from wwm_planner.adapters import XlsxRepository
    wb = openpyxl.load_workbook(FIXTURE)
    ws = wb["Resumen"]
    ws.cell(1, 1).value = "Perfiles de la hoja"
    path = os.path.join(tmp_path, "title.xlsx"); wb.save(path)
    assert XlsxRepository(path).load().profiles[0].name == "Jade PvE"


def test_blank_template_reaches_the_empty_guide_error():
    """The published blank template is read past the Resumen header; with no data it stops at
    the first profile without a guide."""
    import os
    import pytest
    from conftest import HERE
    from wwm_planner.adapters import XlsxRepository
    from wwm_planner.domain import DataError
    template = os.path.join(HERE, os.pardir, "plantilla", "wwm-hoja-de-builds.xlsx")
    with pytest.raises(DataError, match="Could not find the guide for Build 1 PvE"):
        XlsxRepository(template).load()
