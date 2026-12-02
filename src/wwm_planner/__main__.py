"""Command line: python -m wwm_planner <sheet.xlsx> prints the full verification report."""
from __future__ import annotations

import sys
from collections.abc import Sequence

from wwm_planner.adapters.xlsx_repository import XlsxRepository
from wwm_planner.domain.errors import DataError, NoSolution
from wwm_planner.reporting import ReportPresenter
from wwm_planner.solving.milp_solver import MilpSolver
from wwm_planner.verification import BuildVerifier

USAGE = "Usage: python -m wwm_planner <sheet.xlsx>"
EXIT_BAD_DATA = 1
EXIT_USAGE = 2


def main(arguments: Sequence[str]) -> int:
    # The report and the error messages use characters such as "→" and "í" (sheet tab names)
    # that the Windows console code page cannot encode.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if len(arguments) != 1:
        print(USAGE, file=sys.stderr)
        return EXIT_USAGE
    try:
        inventory = XlsxRepository(arguments[0]).load()
        verification = BuildVerifier(MilpSolver()).verify(inventory)
    except (DataError, NoSolution) as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_BAD_DATA
    print(ReportPresenter().render(verification))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
