"""Edge cases of the real sample sheet that are not bad data. Bad data is in
features/data_validation.feature and features/xlsx_adapter.feature."""
from dataclasses import replace

from wwm_planner.domain import Inventory
from wwm_planner.solving import MilpSolver
from wwm_planner.verification import BuildVerifier


def test_unreachable_crit_is_listed_short_not_refused(sample_sheet):
    """17 Crit: options short of Crit are listed instead of refused, next to the one that
    reaches it only by losing godstats (R-VER-05)."""
    pieces, profiles, _ = sample_sheet
    guide = dict(profiles[0].guide)
    guide["Max Phys"] -= 8
    guide["Crit"] += 8
    profile = replace(profiles[0], guide=guide)
    [result] = BuildVerifier(MilpSolver()).verify(Inventory(pieces, (profile,))).profiles
    shortfalls = {(a.score.crit_precision_short > 0, a.score.godstat_lines_lost > 0)
                  for a in result.alternatives}
    assert {(True, False), (False, True)} <= shortfalls
