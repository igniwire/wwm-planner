import glob
import os

import pytest

from wwm_planner.adapters import XlsxRepository
from wwm_planner.verification import BuildVerifier

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "fixtures", "sample_sheet_rev181.xlsx")
# Real exported sheets (optional): every .xlsx in fixtures/real runs the oracle too.
REAL_SHEETS = sorted(glob.glob(os.path.join(HERE, "fixtures", "real", "*.xlsx")))


@pytest.fixture(scope="session")
def sample_sheet():
    repository = XlsxRepository(FIXTURE)
    inventory = repository.load()
    return dict(inventory.pieces), list(inventory.profiles), repository.summary()


@pytest.fixture(scope="session")
def results(sample_sheet):
    pieces, profiles, _ = sample_sheet
    return {r.profile_name: r for r in BuildVerifier().verify(pieces, profiles)}
