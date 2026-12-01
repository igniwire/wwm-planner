"""Bugs that happened once and must not come back."""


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
    from fixture_paths import FIXTURE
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
    from fixture_paths import FIXTURE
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
    from fixture_paths import HERE
    from wwm_planner.adapters import XlsxRepository
    from wwm_planner.domain import DataError
    template = os.path.join(HERE, os.pardir, "plantilla", "wwm-hoja-de-builds.xlsx")
    with pytest.raises(DataError, match="Could not find the guide for Build 1 PvE"):
        XlsxRepository(template).load()
