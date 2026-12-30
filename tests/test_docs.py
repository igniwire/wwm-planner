"""The docs name tests that exist, and the test plan only features that check each rule: a renamed
test or a rule nobody checks does not stay in them unnoticed."""
import re
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parent.parent
FEATURES = REPOSITORY / "tests" / "features"
DOCS = sorted((REPOSITORY / "docs").glob("*.md"))
TEST_PLAN = REPOSITORY / "docs" / "test-plan.md"
# The section that says where the old tests went names tests that are gone, on purpose.
MIGRATION_SECTION = "## 7. Baseline and migration"
TEST_NAME = re.compile(r"\btest_\w+")
# | rule | section | name | status | covered by |
RULE_ROW = re.compile(r"^\| (R-[A-Z]+-\w+) \|.*\| ([^|]*) \|$", re.MULTILINE)
FEATURE_NAME = re.compile(r"`(\w+\.feature)`")


@pytest.mark.parametrize("doc", DOCS, ids=lambda doc: doc.name)
def test_every_test_a_doc_names_exists(doc):
    tests = list((REPOSITORY / "tests").rglob("test_*.py"))
    known = {path.stem for path in tests}
    for path in tests:
        known |= set(TEST_NAME.findall(path.read_text(encoding="utf-8")))
    text = doc.read_text(encoding="utf-8").split(MIGRATION_SECTION)[0]
    assert set(TEST_NAME.findall(text)) - known == set()


def test_every_rule_of_the_plan_is_tagged_in_the_features_it_names():
    rows = RULE_ROW.findall(TEST_PLAN.read_text(encoding="utf-8"))
    named = [(rule, feature) for rule, covered in rows for feature in FEATURE_NAME.findall(covered)]
    assert named
    untagged = [(rule, feature) for rule, feature in named if not re.search(
        rf"@{re.escape(rule)}(?![\w-])", (FEATURES / feature).read_text(encoding="utf-8"))]
    assert untagged == []
