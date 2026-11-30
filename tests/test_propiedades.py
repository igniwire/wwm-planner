"""Propiedades que tiene que cumplir cualquier resultado de la verificación completa."""
from collections import defaultdict

from wwm_planner.domain import CAPPED, GODSTATS, Profile, diff, lines_of
from wwm_planner.verification import BuildVerifier


def test_ocho_piezas_una_por_slot_y_40_lineas(hoja, resultados):
    pieces, profiles, _ = hoja
    for p in profiles:
        sel = resultados[p.name].selection
        assert len(sel) == 8
        assert len({v.piece_name for v in sel}) == 8
        assert sorted(pieces[v.piece_name].slot for v in sel) == sorted(pieces[x].slot for x in p.equipped)
        assert len(lines_of(sel, pieces)) == 40


def test_no_falta_crit_precision_ni_godstats(hoja, resultados):
    pieces, profiles, _ = hoja
    for p in profiles:
        d = diff(lines_of(resultados[p.name].selection, pieces), p.guide)
        for k in CAPPED | {g for g in GODSTATS if p.guide.get(g, 0) > 0}:
            assert d.get(k, 0) >= 0, (p.name, k)


def test_nunca_peor_que_hoy(resultados):
    for r in resultados.values():
        assert r.best_changes <= r.current_changes, r.profile_name


def test_una_pieza_compartida_tiene_una_sola_configuracion(resultados):
    config = defaultdict(set)
    for r in resultados.values():
        for v in r.selection:
            config[v.piece_name].add(v.lines)
    assert all(len(c) == 1 for c in config.values()), {k: c for k, c in config.items() if len(c) > 1}


def test_menor_prioridad_no_cambia_piezas_de_mayor_prioridad(hoja, resultados):
    _, profiles, _ = hoja
    fijadas = {}
    for p in profiles:
        for v in resultados[p.name].selection:
            if v.piece_name in fijadas:
                assert v.lines == fijadas[v.piece_name], (p.name, v.piece_name)
            else:
                fijadas[v.piece_name] = v.lines


def test_retuneos_respetan_relay_y_r(hoja, resultados):
    pieces, _, _ = hoja
    for r in resultados.values():
        for v in r.retunes:
            pc = pieces[v.piece_name]
            assert not pc.relayed and v.line_number != 1
            assert pc.retuned_line is None or v.line_number == pc.retuned_line


def test_build_en_espera_no_recibe_retuneos(hoja):
    pieces, profiles, _ = hoja
    perfiles = [Profile(p.name, p.guide, p.equipped, on_hold=(p.name == "Wings PvP")) for p in profiles]
    res = {r.profile_name: r for r in BuildVerifier().verify(pieces, perfiles)}
    propios = [v for v in res["Wings PvP"].retunes
               if all(v not in res[q].selection for q in res if q != "Wings PvP")]
    assert propios == []


def test_resultado_esperado_rev181(resultados):
    """Regresión: lo que dio la revisión del 28/11 con el inventario de la rev 181."""
    esperado = {"Jade PvE": (1, 1), "Jade PvP": (1, 0), "Healer PvP": (3, 2), "Healer PvE": (2, 1),
                "Tanque PvE": (4, 2), "Wings PvE": (3, 2), "Tanque PvP": (4, 3), "Wings PvP": (3, 2)}
    assert {k: (r.current_changes, r.best_changes) for k, r in resultados.items()} == esperado
