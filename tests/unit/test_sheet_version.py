"""The version written in the sheet (Summary A2) and what the report says about it."""
import pytest

from wwm_planner import __version__
from wwm_planner.adapters.sheet_version import (
    TEMPLATE_CHANGED_IN,
    read_version,
    version_label,
    version_notice,
)

NO_VERSION = ("Sheet with no version (made before 0.1.4): rebuild it with --resize to get the "
              "template's changes")


@pytest.mark.parametrize(("cell", "changed_in", "notice"), [
    ("Sheet version: 0.1.4", "0.1.6",
     "Sheet version 0.1.4; the template changed in 0.1.6: rebuild it with --resize to get the changes"),
    ("Sheet version: 0.1.9", "0.1.10",      # numbers, not text: 9 comes before 10
     "Sheet version 0.1.9; the template changed in 0.1.10: rebuild it with --resize to get the changes"),
    ("Sheet version: 0.1.6", "0.1.6", None),
    ("Sheet version: 0.2.0", "0.1.10", None),
    (None, "0.1.6", NO_VERSION),
    ("my own note", "0.1.6", NO_VERSION),
    ("Sheet version: soon", "0.1.6", NO_VERSION),
])
def test_the_notice_appears_only_when_the_template_changed_after_the_sheet(cell, changed_in, notice):
    assert version_notice(cell, changed_in) == notice


def test_a_sheet_of_this_version_gets_no_notice():
    assert version_notice(version_label()) is None


def test_the_template_did_not_change_in_a_version_still_to_come():
    assert read_version(f"Sheet version: {TEMPLATE_CHANGED_IN}") <= read_version(version_label())
    assert version_label() == f"Sheet version: {__version__}"
