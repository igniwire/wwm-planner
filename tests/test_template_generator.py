"""The blank template is built from code (adapters/xlsx_template.py): the committed template is
exactly what the code builds, and the code's lists are the catalog's and the reader's."""
import hashlib

import pytest
from fixture_paths import TEMPLATE
from openpyxl import load_workbook
from template_comparison import cell_content, validations, workbook_differences

from wwm_planner.adapters import xlsx_template
from wwm_planner.adapters.sheet_version import SHEET_VERSION_CELL, TEMPLATE_CHANGED_IN
from wwm_planner.adapters.xlsx_repository import RELAY_VALUES, SUMMARY_TAB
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


# The template of TEMPLATE_CHANGED_IN: what its cells hold and accept, without its version.
TEMPLATE_FINGERPRINT = ("0.1.6", "dba5f6b590479200")


def fingerprint(workbook) -> str:
    content = []
    for sheet in workbook:
        content += [(sheet.title, cell.coordinate, cell_content(cell.value))
                    for row in sheet.iter_rows() for cell in row if cell.value is not None
                    and (sheet.title, (cell.row, cell.column)) != (SUMMARY_TAB, SHEET_VERSION_CELL)]
        content += sorted((sheet.title, *map(str, rule[:-1]), str(sorted(rule[-1])))
                          for rule in validations(sheet))
    return hashlib.sha256(repr(content).encode()).hexdigest()[:16]


def test_a_changed_template_says_in_which_version_it_changed(built):
    """Players with an older sheet are told only if TEMPLATE_CHANGED_IN moves. When this fails, set
    it to the version being prepared, and write that version and the new fingerprint above."""
    assert (TEMPLATE_CHANGED_IN, fingerprint(built)) == TEMPLATE_FINGERPRINT
