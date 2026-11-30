"""Oráculo: el conteo del script tiene que dar lo mismo que el Resumen de la hoja."""
import pytest
from conftest import FIXTURE, REALES

from load_xlsx import load
from wwm_planner.domain import changes, diff, lines_of


@pytest.mark.parametrize("path", [FIXTURE] + REALES)
def test_conteo_igual_al_resumen(path):
    pieces, profiles, summary = load(path)
    for p in profiles:
        lines = lines_of(p.equipped, pieces)
        assert len(lines) == 40, p.name
        d = diff(lines, p.guide)
        esperado = summary[p.name]
        assert changes(lines, p.guide) == esperado["changes"], p.name
        assert {k: v for k, v in d.items() if v > 0} == esperado["extra"], p.name
        assert {k: -v for k, v in d.items() if v < 0} == esperado["missing"], p.name
