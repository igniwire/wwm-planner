"""Oracle: the tool's count must match the sheet's Resumen tab."""
import pytest
from fixture_paths import FIXTURE, REAL_SHEETS

from wwm_planner.adapters import XlsxRepository
from wwm_planner.domain import changes, diff, equipped_lines


@pytest.mark.parametrize("path", [FIXTURE] + REAL_SHEETS)
def test_count_matches_the_summary(path):
    repository = XlsxRepository(path)
    inventory = repository.load()
    pieces, profiles, summary = inventory.pieces, inventory.profiles, repository.summary()
    for p in profiles:
        lines = equipped_lines(p.equipped, pieces)
        assert len(lines) == 40, p.name
        d = diff(lines, p.guide)
        expected = summary[p.name]
        assert changes(lines, p.guide) == expected.changes, p.name
        assert {k: v for k, v in d.items() if v > 0} == expected.extra, p.name
        assert {k: -v for k, v in d.items() if v < 0} == expected.missing, p.name
