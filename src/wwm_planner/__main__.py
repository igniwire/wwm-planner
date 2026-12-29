"""Command line: python -m wwm_planner <sheet.xlsx> prints the full verification report;
python -m wwm_planner --check proves the optimizer runs here (self_check.py);
python -m wwm_planner --check <sheet.xlsx> says whether the sheet needs an update;
python -m wwm_planner --resize <sheet.xlsx> <new.xlsx> [--profiles N] rebuilds the sheet with N
profile slots and its Catalog's weapons and godstats (adapters/xlsx_resize.py)."""
from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from io import TextIOWrapper

USAGE = ("Usage: python -m wwm_planner <sheet.xlsx>, or --check to test the optimizer, or "
         "--check <sheet.xlsx> to compare its version with the template, or "
         "--resize <sheet.xlsx> <new.xlsx> [--profiles N] to rebuild the sheet")
CHECK_OPTION = "--check"
RESIZE_OPTION, PROFILES_OPTION = "--resize", "--profiles"
OPTION_PREFIX = "--"
EXIT_BAD_DATA = 1
EXIT_USAGE = 2
EXIT_NOT_READY = 3


def report(sheet_path: str) -> str:
    # Imported here so that a missing library is reported by main, not as a traceback.
    from wwm_planner.adapters.xlsx_repository import XlsxRepository
    from wwm_planner.reporting import ReportPresenter
    from wwm_planner.solving.milp_solver import MilpSolver
    from wwm_planner.verification import BuildVerifier

    repository = XlsxRepository(sheet_path)
    text = ReportPresenter().render(BuildVerifier(MilpSolver()).verify(repository.load()))
    notice = repository.version_notice()
    return f"{notice}\n{text}" if notice else text


def self_check() -> str:
    from wwm_planner.self_check import run_self_check

    return run_self_check()


def sheet_check(sheet_path: str) -> str:
    from wwm_planner.adapters.xlsx_repository import XlsxRepository

    return XlsxRepository(sheet_path).version_status()


def resize(arguments: Sequence[str]) -> str:
    """arguments: <sheet.xlsx> <new.xlsx> [--profiles N] (already checked by command)."""
    from wwm_planner.adapters.xlsx_resize import resize_sheet
    source, destination, *rest = arguments
    slots = int(rest[1]) if rest else None
    return resize_sheet(source, destination, slots).summary(destination)


def command(arguments: Sequence[str]) -> Callable[[], str] | None:
    """What to run, or None when the arguments are not a valid use."""
    if len(arguments) == 1 and arguments[0] == CHECK_OPTION:
        return self_check
    if (len(arguments) == 2 and arguments[0] == CHECK_OPTION
            and not arguments[1].startswith(OPTION_PREFIX)):
        return lambda: sheet_check(arguments[1])
    if len(arguments) == 1 and not arguments[0].startswith(OPTION_PREFIX):
        return lambda: report(arguments[0])
    if arguments and arguments[0] == RESIZE_OPTION:
        rest = list(arguments[1:])
        if len(rest) == 2 or (len(rest) == 4 and rest[2] == PROFILES_OPTION
                              and rest[3].isdigit()):
            return lambda: resize(rest)
    return None


def main(arguments: Sequence[str]) -> int:
    # The report and the error messages use characters such as "→" and "í" (sheet tab names)
    # that the Windows console code page cannot encode.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
    run = command(arguments)
    if run is None:
        print(USAGE, file=sys.stderr)
        return EXIT_USAGE
    from wwm_planner.domain.errors import DataError, SolverError
    from wwm_planner.self_check import SelfCheckFailed

    try:
        print(run())
    except ModuleNotFoundError as error:
        print(f"Error: missing Python library: {error.name}", file=sys.stderr)
        return EXIT_NOT_READY
    except (SelfCheckFailed, SolverError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_NOT_READY
    except DataError as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_BAD_DATA
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
