"""SKILL.md names the sheet's columns the way the English template writes them. The template was
Spanish until 2026-12-02 and a few old column names stayed in SKILL.md ("Control en OK", «Para»)
with no test to notice: Claude would look for columns the sheet no longer has."""
import re
from pathlib import Path

import pytest
from openpyxl import load_workbook

from fixture_paths import HERE, TEMPLATE
from template_filling import PROFILE_SLOTS

SKILL = Path(HERE).parent / "skill" / "wwm-planner" / "SKILL.md"
# Header row of each tab whose columns SKILL.md names.
HEADER_ROWS = {"Summary": 3, "Steps": 1}
# The columns SKILL.md names, by tab: each must be a header in the template.
NAMED_COLUMNS = [("Summary", "Check"), ("Summary", "On hold"), ("Summary", "Path"),
                 ("Steps", "For"), ("Steps", "Available")]
# Old Spanish column names that are not also the English ones (Slot, Tier and Relay did not change).
RETIRED_COLUMNS = ["Piezas", "Líneas", "Cambios hoy", "Sobra", "Falta", "Control", "Pieza", "Línea R",
                   "Nombre en el juego", "Notas", "Para", "Estado", "Disponible", "Línea R hoy", "Buscar",
                   "También sirve", "Resultado", "Último retuneo", "Paso", "Perfil", "Guía"]
# How SKILL.md names a column: quoted («Para»), or a check result ("Control en OK").
COLUMN_MENTIONS = [r"«{name}»", r"\b{name} en OK\b", r"\by {name}\b(?=[;.])",
                   r"\bcolumna {name}\b"]
# How SKILL.md names the profile slots Claude writes over («Carga inicial»).
PROFILE_RANGE = r"Summary A(\d+):A(\d+)"


@pytest.fixture(scope="module")
def skill_text() -> str:
    return SKILL.read_text(encoding="utf-8")


@pytest.mark.parametrize("tab, column", NAMED_COLUMNS)
def test_each_column_skill_md_names_is_in_the_template(skill_text, tab, column):
    headers = [cell.value for cell in load_workbook(TEMPLATE)[tab][HEADER_ROWS[tab]]]
    assert column in headers
    assert any(re.search(pattern.format(name=re.escape(column)), skill_text) for pattern in COLUMN_MENTIONS)


def test_skill_md_names_no_old_spanish_column(skill_text):
    found = [match.group(0) for name in RETIRED_COLUMNS for pattern in COLUMN_MENTIONS
             for match in re.finditer(pattern.format(name=re.escape(name)), skill_text)]
    assert found == []


def test_the_profile_slots_skill_md_names_are_the_template_example_names(skill_text):
    """Claude writes the profiles over the example names in the range SKILL.md gives and clears
    the rest: a wrong range would leave example names the reader takes for profiles."""
    match = re.search(PROFILE_RANGE, skill_text)
    assert match
    first, last = (int(row) for row in match.groups())
    summary = load_workbook(TEMPLATE)["Summary"]
    names = [summary.cell(row, 1).value for row in range(first, last + 1)]
    assert summary.cell(first - 1, 1).value.startswith("Profile")
    assert len(names) == PROFILE_SLOTS and all(names)
    assert summary.cell(last + 1, 1).value is None
