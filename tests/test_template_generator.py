"""The blank template is built from code (adapters/xlsx_template.py): the committed template is
exactly what the code builds, and the code's lists are the catalog's and the reader's."""
import pytest
from fixture_paths import TEMPLATE
from openpyxl import load_workbook
from template_comparison import workbook_differences

from wwm_planner.adapters import xlsx_template
from wwm_planner.adapters.xlsx_repository import RELAY_VALUES
from wwm_planner.adapters.xlsx_template import SheetLayout, build_workbook
from wwm_planner.domain import BASE_GUIDE_ROWS, BASE_LINES, DEFAULT_CATALOG


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    path = tmp_path_factory.mktemp("built") / "template.xlsx"
    build_workbook().save(path)
    return load_workbook(path)


def test_the_committed_template_is_what_the_code_builds(built):
    """Regenerate it with tools/build_template.py (then clean it) when this fails."""
    assert workbook_differences(load_workbook(TEMPLATE), built) == []


def test_the_template_lists_the_default_catalog():
    layout = SheetLayout()
    assert set(layout.weapons) == DEFAULT_CATALOG.weapons
    assert set(layout.godstats) == DEFAULT_CATALOG.godstats
    assert set(layout.guide_rows) == BASE_GUIDE_ROWS | DEFAULT_CATALOG.godstats
    assert set(layout.lines) == BASE_LINES | DEFAULT_CATALOG.godstats
    assert len(layout.lines) == len(set(layout.lines))


def test_the_relay_dropdown_offers_what_the_reader_accepts():
    assert sorted(xlsx_template.RELAY_DROPDOWN) == sorted(RELAY_VALUES)


def test_a_formula_over_the_excel_limit_is_refused():
    too_many = tuple(f"Godstat {number}" for number in range(100))
    with pytest.raises(ValueError, match="over Excel's 8192"):
        build_workbook(SheetLayout(godstats=too_many))
