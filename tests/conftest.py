import glob
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skill", "wwm-planner", "scripts"))

from load_xlsx import load  # noqa: E402
from wwm_planner.verification import BuildVerifier  # noqa: E402

FIXTURE = os.path.join(HERE, "fixtures", "hoja_rev181.xlsx")
# Hojas reales exportadas (opcional): cualquier .xlsx en fixtures/reales corre el oráculo.
REALES = sorted(glob.glob(os.path.join(HERE, "fixtures", "reales", "*.xlsx")))


@pytest.fixture(scope="session")
def hoja():
    return load(FIXTURE)


@pytest.fixture(scope="session")
def resultados(hoja):
    pieces, profiles, _ = hoja
    return {r.profile_name: r for r in BuildVerifier().verify(pieces, profiles)}
