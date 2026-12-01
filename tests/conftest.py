import glob
import os

import pytest

from wwm_planner.adapters import XlsxRepository
from wwm_planner.verification import BuildVerifier

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "fixtures", "sample_sheet_rev181.xlsx")
# Real exported sheets (optional): every .xlsx in fixtures/real runs the oracle too.
REAL_SHEETS = sorted(glob.glob(os.path.join(HERE, "fixtures", "real", "*.xlsx")))


RULE_TAG_PREFIX = "R-"


def pytest_bdd_apply_tag(tag, function):
    """Rule-ID tags (@R-COUNT-01) only trace a scenario to its SKILL.md rule (docs/test-plan.md);
    they are not pytest markers."""
    if tag.startswith(RULE_TAG_PREFIX):
        return True
    return None


@pytest.fixture(scope="session")
def sample_sheet():
    repository = XlsxRepository(FIXTURE)
    inventory = repository.load()
    return dict(inventory.pieces), list(inventory.profiles), repository.summary()


@pytest.fixture(scope="session")
def results(sample_sheet):
    pieces, profiles, _ = sample_sheet
    return {r.profile_name: r for r in BuildVerifier().verify(pieces, profiles)}
