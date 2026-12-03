"""Self-check: solve a small inventory whose answer is known, to prove the optimizer runs here.

Run before the first verification of a conversation (python -m wwm_planner --check): it fails
on a missing library or on a solver that gives a different answer, before any player data is
involved.
"""
from __future__ import annotations

import platform

from wwm_planner import __version__
from wwm_planner.domain.inventory import Inventory
from wwm_planner.domain.piece import Piece
from wwm_planner.domain.profile import Profile
from wwm_planner.domain.slots import ARMOR_SLOTS

FINISHED_LINES = ("Max Phys", "Power", "Crit", "Agility", "Momentum")
SLOTS = ("Fan", "Umbrella", *ARMOR_SLOTS)
RETUNABLE_PIECE = "Bracer"
# The retunable piece has a Min Phys where the guide wants Momentum, on line 5 (no R line yet).
RETUNABLE_LINES = ("Max Phys", "Power", "Crit", "Agility", "Min Phys")
RETUNED_LINE_NUMBER = 5
WANTED_LINE = "Momentum"
EXPECTED_CHANGES_TODAY = 1
EXPECTED_POSSIBLE_CHANGES = 0


class SelfCheckFailed(Exception):
    """The optimizer ran but did not give the known answer."""


def sample_inventory() -> Inventory:
    """Seven relayed pieces that match the guide and one Bracer that can still retune line 5."""
    pieces = {slot: Piece(slot, slot, RETUNABLE_LINES if slot == RETUNABLE_PIECE else FINISHED_LINES,
                          relayed=slot != RETUNABLE_PIECE)
              for slot in SLOTS}
    guide = {line: len(SLOTS) for line in FINISHED_LINES}
    return Inventory(pieces, (Profile("Self-check", guide, SLOTS),))


def run_self_check() -> str:
    """The ready line with the versions in use; raises SelfCheckFailed on a wrong answer and
    ModuleNotFoundError on a missing library (imported here, so that SelfCheckFailed can be
    imported without them)."""
    import numpy
    import openpyxl
    import scipy

    from wwm_planner.solving.milp_solver import MilpSolver
    from wwm_planner.verification import BuildVerifier

    [result] = BuildVerifier(MilpSolver()).verify(sample_inventory()).profiles
    best = result.alternatives[0]
    retunes = [(variant.piece_name, variant.line_number, variant.new_line)
               for variant in best.retunes]
    expected = [(RETUNABLE_PIECE, RETUNED_LINE_NUMBER, WANTED_LINE)]
    if (result.current_changes != EXPECTED_CHANGES_TODAY
            or best.score.possible_changes != EXPECTED_POSSIBLE_CHANGES or retunes != expected):
        raise SelfCheckFailed(
            f"the self-check found {result.current_changes} changes today, "
            f"{best.score.possible_changes} possible and retunes {retunes} "
            f"(expected {EXPECTED_CHANGES_TODAY}, {EXPECTED_POSSIBLE_CHANGES} and {expected})")
    return (f"Optimizer ready: wwm-planner {__version__} (Python {platform.python_version()}, "
            f"numpy {numpy.__version__}, scipy {scipy.__version__}, openpyxl {openpyxl.__version__})")
