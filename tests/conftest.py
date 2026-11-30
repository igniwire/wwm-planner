import glob
import os

import pytest

from wwm_planner.adapters import XlsxRepository
from wwm_planner.verification import BuildVerifier

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "fixtures", "hoja_rev181.xlsx")
# Hojas reales exportadas (opcional): cualquier .xlsx en fixtures/reales corre el oráculo.
REALES = sorted(glob.glob(os.path.join(HERE, "fixtures", "reales", "*.xlsx")))


@pytest.fixture(scope="session")
def hoja():
    repository = XlsxRepository(FIXTURE)
    inventory = repository.load()
    return dict(inventory.pieces), list(inventory.profiles), repository.summary()


@pytest.fixture(scope="session")
def resultados(hoja):
    pieces, profiles, _ = hoja
    return {r.profile_name: r for r in BuildVerifier().verify(pieces, profiles)}
