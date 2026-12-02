"""Command line: python -m wwm_planner <sheet.xlsx> prints the full verification report;
python -m wwm_planner --check proves the optimizer runs here (self_check.py)."""
from __future__ import annotations

import sys
from collections.abc import Sequence

USAGE = "Usage: python -m wwm_planner <sheet.xlsx>, or --check to test the optimizer"
CHECK_OPTION = "--check"
EXIT_BAD_DATA = 1
EXIT_USAGE = 2
EXIT_NOT_READY = 3


def report(sheet_path: str) -> str:
    # Imported here so that a missing library is reported by main, not as a traceback.
    from wwm_planner.adapters.xlsx_repository import XlsxRepository
    from wwm_planner.reporting import ReportPresenter
    from wwm_planner.solving.milp_solver import MilpSolver
    from wwm_planner.verification import BuildVerifier

    inventory = XlsxRepository(sheet_path).load()
    return ReportPresenter().render(BuildVerifier(MilpSolver()).verify(inventory))


def self_check() -> str:
    from wwm_planner.self_check import run_self_check

    return run_self_check()


def main(arguments: Sequence[str]) -> int:
    # The report and the error messages use characters such as "→" and "í" (sheet tab names)
    # that the Windows console code page cannot encode.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if len(arguments) != 1:
        print(USAGE, file=sys.stderr)
        return EXIT_USAGE
    from wwm_planner.domain.errors import DataError
    from wwm_planner.self_check import SelfCheckFailed

    try:
        print(self_check() if arguments[0] == CHECK_OPTION else report(arguments[0]))
    except ModuleNotFoundError as error:
        print(f"Error: missing Python library: {error.name}", file=sys.stderr)
        return EXIT_NOT_READY
    except SelfCheckFailed as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_NOT_READY
    except DataError as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_BAD_DATA
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
