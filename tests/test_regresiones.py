"""Errores que ya pasaron una vez y no tienen que volver."""


def test_desempate_no_retunea_piezas_de_otros_perfiles(hoja, resultados):
    """28/11: con los mismos cambios, la primera versión retuneaba la Pechera · W (de Wings)
    para el Tanque PvE y arrastraba cambios a otros perfiles. Si hay una opción igual de buena
    con una pieza que no usa nadie más, tiene que elegir esa."""
    _, profiles, _ = hoja
    tanque = resultados["Tanque PvE"]
    retuneadas = {v.piece_name for v in tanque.retunes}
    assert "Pechera · W" not in retuneadas
    assert "Colgante G" in retuneadas
    assert tanque.best_changes == 2


def test_lector_y_guias_pvp_derivadas(hoja):
    """Las columnas PvP de Guías son fórmulas: sin valor guardado se derivan del PvE."""
    _, profiles, _ = hoja
    g = {p.name: p.guide for p in profiles}
    assert g["Jade PvP"]["Vs. Player"] == 2 and "DMG vs Boss" not in g["Jade PvP"]
    assert sum(g["Tanque PvP"].values()) == 40
    assert g["Healer PvP"]["Vs. Player"] == 2


def test_lector_historial_de_r(hoja):
    pieces, _, _ = hoja
    assert pieces["Bracer E"].excluded_outcomes == {"Max Silkbind", "Min Phys"}
    assert pieces["Bracer E"].retune_history_known
    assert not pieces["Lanza · T"].retune_history_known
    assert pieces["Greaves · J PvP"].relayed and pieces["Colgante · H"].relayed


def test_desempate_caso_armado():
    """Caso donde el error del desempate sí cambia el resultado: retunear el Disco S, que
    también usa el perfil Q (y lo empeoraría), o pasar al Disco U, que no usa nadie, y retunear
    ese. Los dos dejan al perfil P en 0 cambios; tiene que elegir el U para no empeorar a Q."""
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
    disco = ("Max Phys", "Power", "Crit", "Agility", "Min Phys")
    pieces["Disc S"] = Piece("Disc S", "Disc", disco, retuned_line=5)
    pieces["Disc U"] = Piece("Disc U", "Disc", disco, retuned_line=5)

    def guide(extra):
        g = {}
        for l in [l for v in base.values() for l in v] + list(extra):
            g[l] = g.get(l, 0) + 1
        return g
    p = Profile("P", guide(("Max Phys", "Power", "Crit", "Agility", "Momentum")), list(base) + ["Disc S"])
    q = Profile("Q", guide(disco), list(base) + ["Disc S"])       # a Q le sirve el Min
    sel = MilpSolver().solve(SelectionRequest(p, pieces, other_profiles=(q,)))
    d = [v for v in sel if v.piece_name.startswith("Disc")][0]
    assert d.piece_name == "Disc U" and d.new_line == "Momentum"
    # Si el retuneo no empeorara a Q, no hay motivo para cambiar de disco.
    q_ok = Profile("Q", guide(("Max Phys", "Power", "Crit", "Agility", "Momentum")), list(base) + ["Disc S"])
    sel = MilpSolver().solve(SelectionRequest(p, pieces, other_profiles=(q_ok,)))
    assert [v for v in sel if v.piece_name.startswith("Disc")][0].piece_name == "Disc S"


def test_healer_pvp_retunea_el_bracer_e_que_tambien_mejora_a_wings(resultados):
    """28/11 (segunda versión): el desempate evitaba el Bracer E por ser compartido, aunque el
    retuneo también mejora a Wings PvP. Tiene que proponer el paso 42 y nada más."""
    hp = resultados["Healer PvP"]
    assert hp.best_changes == 2
    assert hp.swaps == []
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


def test_never_retunes_a_shared_piece_that_makes_another_profile_worse():
    """SKILL.md (owner decision 2026-11-30): a shared piece is retuned only when no other
    profile that uses it ends up worse. Disc S is the only disc; retuning it would bring P to
    0 changes but take away the Min Phys that Q needs, so P keeps it as it is (1 change)."""
    from wwm_planner.domain import Piece, Profile, changes, lines_of
    from wwm_planner.solving import BruteForceSolver, MilpSolver, SelectionRequest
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
    request = SelectionRequest(p, pieces, other_profiles=(q,))
    for solver in (MilpSolver(), BruteForceSolver()):
        selection = solver.solve(request)
        assert not any(v.is_retune for v in selection), type(solver).__name__
        assert changes(lines_of(selection, pieces), p.guide) == 1
