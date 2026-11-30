"""Reglas del retuneo, con casos reales del historial del jugador."""
from dataclasses import replace

import pytest

from wwm_planner.domain import ORIGIN_ONLY, PATH_MAX, DataError, Piece
from wwm_planner.retuning import (library_odds, piece_lines_are_valid, piece_variants,
                                  retune_outcomes)


def by_lib(piece, line, lib):
    return {x for x, libs in retune_outcomes(piece, line).items() if lib in libs}


# --- Reglas generales -----------------------------------------------------------------------

def test_linea_1_nunca_se_retunea(hoja):
    pieces, _, _ = hoja
    for pc in pieces.values():
        assert retune_outcomes(pc, 1) == {}
        assert all(v.line_number != 1 for v in piece_variants(pc))


def test_r_en_linea_1_es_un_error():
    with pytest.raises(DataError):
        Piece("X", "Disc", ("Max Phys",) * 2 + ("Power", "Crit", "Agility"), retuned_line=1)


def test_pieza_relayeada_no_se_retunea(hoja):
    pieces, _, _ = hoja
    for pc in pieces.values():
        if pc.relayed:
            assert len(piece_variants(pc)) == 1


def test_con_r_solo_se_retunea_esa_linea(hoja):
    pieces, _, _ = hoja
    for pc in pieces.values():
        if pc.retuned_line is not None and not pc.relayed:
            assert {v.line_number for v in piece_variants(pc) if v.is_retune} <= {pc.retuned_line}


def test_nunca_sale_una_linea_de_origen(hoja):
    pieces, _, _ = hoja
    for pc in pieces.values():
        for v in piece_variants(pc):
            if v.is_retune:
                assert v.new_line not in ORIGIN_ONLY


def test_momentum_y_affinity_solo_con_bellstrike(hoja):
    pieces, _, _ = hoja
    for pc in pieces.values():
        for v in piece_variants(pc):
            if v.new_line in ("Momentum", "Affinity"):
                assert v.libraries == ("Bellstrike",)


def test_en_armas_el_max_de_camino_es_formless(hoja):
    pieces, _, _ = hoja
    lanza = pieces["Lanza · T"]
    out = retune_outcomes(lanza, 5)
    assert "Max Formless" in out
    assert not {"Max Silkbind", "Max Bamboocut", "Max Stonesplit"} & set(out)


# --- Límites por pieza ------------------------------------------------------------------------

@pytest.mark.parametrize("slot,lines,ok", [
    ("Disc", ("Max Phys", "Max Phys", "Power", "Crit", "Agility"), True),
    ("Disc", ("Power", "Max Phys", "Power", "Crit", "Agility"), True),          # repite la línea 1: vale
    ("Disc", ("Max Phys", "Power", "Crit", "Power", "Agility"), False),         # repite entre 2 y 5
    ("Helm", ("Power", "Max Phys", "Crit", "Power", "Agility"), False),         # casco: 2 Power
    ("Helm", ("Max Phys", "Crit", "Agility", "Max Phys", "Power"), False),      # casco: 2 Max
    ("Chest", ("Power", "Max Phys", "Crit", "Power", "Agility"), False),       # pechera: 2 Power
    ("Disc", ("Power", "Max Phys", "Crit", "Power", "Agility"), True),          # en un disco vale
    ("Bracer", ("Crit", "Crit", "Power", "Max Phys", "Agility"), True),          # se repite la línea 1
    ("Bracer", ("Power", "Crit", "Crit", "Max Phys", "Agility"), False),         # se repite otra
])
def test_limites(slot, lines, ok):
    assert piece_lines_are_valid(list(lines), slot) is ok


def test_no_salen_dos_max_de_camino():
    pc = Piece("X", "Bracer", ("Power", "Max Silkbind", "Crit", "Agility", "Vs. Player"), retuned_line=4)
    assert not set(retune_outcomes(pc, 4)) & PATH_MAX


def test_pieza_de_origen_con_dos_max_de_camino_es_valida(hoja):
    pieces, _, _ = hoja
    ge = pieces["Greaves E"]  # Crit · Crit · Max Stonesplit · Max Bellstrike · DMG vs Boss
    assert sum(l in PATH_MAX for l in ge.lines) == 2
    for ln in (2, 3, 4, 5):
        assert not set(retune_outcomes(ge, ln)) & PATH_MAX


# --- Casos reales (lo que mostró la vista previa) ------------------------------------------------

def test_bracer_e_con_silkbind_solo_power(hoja):
    pieces, _, _ = hoja
    assert by_lib(pieces["Bracer E"], 3, "Silkbind") == {"Power"}


def test_bracer_htw_con_silkbind_quedan_max_silkbind_crit_power(hoja):
    pieces, _, _ = hoja   # vista previa del 26/11 más el intento del 28/11 (Agility)
    assert by_lib(pieces["Bracer · H+T+W"], 5, "Silkbind") == {"Max Silkbind", "Crit", "Power"}


def test_colgante_g_con_bellstrike_quedan_momentum_o_crit(hoja):
    pieces, _, _ = hoja   # vista previa del 27/11
    assert by_lib(pieces["Colgante G"], 4, "Bellstrike") == {"Momentum", "Crit"}


def test_disco_f_antes_del_paso_38_solo_podia_dar_max(hoja):
    pieces, _, _ = hoja
    antes = replace(pieces["Disco · H"],
                    lines=("Max Phys", "Power", "Max Silkbind", "Crit", "Agility"),
                    excluded_outcomes=frozenset({"Min Phys"}))
    assert by_lib(antes, 3, "Silkbind") == {"Max Phys"}


def test_colgante_h_no_puede_dar_power_ni_max(hoja):
    pieces, _, _ = hoja
    abierto = replace(pieces["Colgante · H"], relayed=False)
    out = retune_outcomes(abierto, 5)
    assert "Power" not in out and "Max Phys" not in out


def test_historial_desconocido_pide_confirmar(hoja):
    pieces, _, _ = hoja
    vs = [v for v in piece_variants(pieces["Lanza · T"]) if v.is_retune]
    assert vs and all(v.confirm_in_preview for v in vs)
    vs = [v for v in piece_variants(pieces["Bracer E"]) if v.is_retune]
    assert vs and not any(v.confirm_in_preview for v in vs)


def test_tope_general_de_max_y_power_lo_cubre_la_regla_de_lineas_distintas():
    """Con las líneas 2 a 5 distintas, una pieza nunca llega a 3 Max ni a 4 entre Max y Power:
    el único tope que limita de verdad es el de casco y pechera (1 Max y 1 Power)."""
    from itertools import product
    pool = ["Max Phys", "Power", "Crit", "Agility", "Momentum"]
    for lines in product(pool, repeat=5):
        if len(set(lines[1:])) == 4:
            assert lines.count("Max Phys") <= 2
            assert lines.count("Max Phys") + lines.count("Power") <= 3


# --- Recomendación de biblioteca ------------------------------------------------------------

def test_biblioteca_colgante_g(hoja):
    pieces, _, _ = hoja
    assert library_odds(pieces["Colgante G"], 4, "Momentum") == [("Bellstrike", 1, 2)]


def test_biblioteca_bracer_e(hoja):
    pieces, _, _ = hoja
    assert library_odds(pieces["Bracer E"], 3, "Power")[0] == ("Silkbind", 1, 1)


def test_biblioteca_bracer_p_silkbind_mejor_que_bellstrike(hoja):
    """Paso 29: con Bellstrike hay 5 opciones (Power, Max, Max Bellstrike, Crit, Affinity);
    con Silkbind, 4 (Power, Max, Max Silkbind, Crit)."""
    pieces, _, _ = hoja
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
