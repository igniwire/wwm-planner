"""Errores que ya pasaron una vez y no tienen que volver."""


def test_desempate_no_retunea_piezas_de_otros_perfiles(hoja, resultados):
    """28/11: con los mismos cambios, la primera versión retuneaba la Pechera · W (de Wings)
    para el Tanque PvE y arrastraba cambios a otros perfiles. Si hay una opción igual de buena
    con una pieza que no usa nadie más, tiene que elegir esa."""
    _, profiles, _ = hoja
    tanque = resultados["Tanque PvE"]
    retuneadas = {v.piece for v in tanque.retunes}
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
    assert pieces["Bracer E"].excluded == {"Max Silkbind", "Min Phys"}
    assert pieces["Bracer E"].r_history_known
    assert not pieces["Lanza · T"].r_history_known
    assert pieces["Greaves · J PvP"].frozen and pieces["Colgante · H"].frozen


def test_desempate_caso_armado():
    """Caso donde el error del desempate sí cambia el resultado: retunear el Disco S, que
    también usa el perfil Q (y lo empeoraría), o pasar al Disco U, que no usa nadie, y retunear
    ese. Los dos dejan al perfil P en 0 cambios; tiene que elegir el U para no empeorar a Q."""
    from optimizer import Piece, Profile, solve_profile
    base = {
        "Abanico": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
        "Paraguas": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
        "Colgante": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
        "Casco": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
        "Pechera": ("Crit", "Max Phys", "Power", "Agility", "Momentum"),
        "Greaves": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
        "Bracer": ("Max Phys", "Power", "Crit", "Agility", "Momentum"),
    }
    pieces = {s: Piece(s, s, l, frozen=True) for s, l in base.items()}
    disco = ("Max Phys", "Power", "Crit", "Agility", "Min Phys")
    pieces["Disco S"] = Piece("Disco S", "Disco", disco, r=5)
    pieces["Disco U"] = Piece("Disco U", "Disco", disco, r=5)

    def guide(extra):
        g = {}
        for l in [l for v in base.values() for l in v] + list(extra):
            g[l] = g.get(l, 0) + 1
        return g
    p = Profile("P", guide(("Max Phys", "Power", "Crit", "Agility", "Momentum")), list(base) + ["Disco S"])
    q = Profile("Q", guide(disco), list(base) + ["Disco S"])       # a Q le sirve el Min
    sel = solve_profile(p, pieces, {}, others=[q])
    d = [v for v in sel if v.piece.startswith("Disco")][0]
    assert d.piece == "Disco U" and d.new == "Momentum"
    # Si el retuneo no empeorara a Q, no hay motivo para cambiar de disco.
    q_ok = Profile("Q", guide(("Max Phys", "Power", "Crit", "Agility", "Momentum")), list(base) + ["Disco S"])
    sel = solve_profile(p, pieces, {}, others=[q_ok])
    assert [v for v in sel if v.piece.startswith("Disco")][0].piece == "Disco S"


def test_healer_pvp_retunea_el_bracer_e_que_tambien_mejora_a_wings(resultados):
    """28/11 (segunda versión): el desempate evitaba el Bracer E por ser compartido, aunque el
    retuneo también mejora a Wings PvP. Tiene que proponer el paso 42 y nada más."""
    hp = resultados["Healer PvP"]
    assert hp.best_changes == 2
    assert hp.swaps == []
    assert [(v.piece, v.new) for v in hp.retunes] == [("Bracer E", "Power")]
