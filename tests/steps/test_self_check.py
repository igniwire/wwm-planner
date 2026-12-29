"""Steps for features/self_check.feature: main() runs in-process so a library can be hidden."""
import sys
from itertools import count
from types import SimpleNamespace

from fixture_paths import FIXTURE
from pytest_bdd import given, parsers, scenarios, then, when

from wwm_planner import self_check
from wwm_planner.__main__ import main

scenarios("../features/self_check.feature")

SAMPLE_SHEET_ARGUMENT = "sample sheet"
# scipy.optimize.milp: neither solved (0) nor proved impossible (2).
NUMERICAL_FAILURE = 4
# Modules that cache a library: removed too, so hiding the library forces a fresh import.
OPTIMIZER_MODULES = ("wwm_planner.solving", "wwm_planner.verification",
                     "wwm_planner.adapters", "wwm_planner.reporting")


@given(parsers.parse("the Python library {library} is missing"))
def library_is_missing(monkeypatch, library):
    for name in list(sys.modules):
        if name == library or name.startswith(f"{library}.") or name.startswith(OPTIMIZER_MODULES):
            monkeypatch.delitem(sys.modules, name)
    monkeypatch.setitem(sys.modules, library, None)


@given(parsers.parse("the self-check expects {changes:d} changes today"))
def expects_changes(monkeypatch, changes):
    monkeypatch.setattr(self_check, "EXPECTED_CHANGES_TODAY", changes)


@given(parsers.parse("the solver gives up on its search number {number:d}"))
def solver_gives_up(monkeypatch, number):
    """Every other search is solved for real: options found before it must not hide the failure."""
    from wwm_planner.solving import milp_solver
    solve, searches = milp_solver.milp, count(1)

    def milp(*arguments, **options):
        if next(searches) == number:
            return SimpleNamespace(status=NUMERICAL_FAILURE, message="numerical difficulties", x=None)
        return solve(*arguments, **options)

    monkeypatch.setattr(milp_solver, "milp", milp)


@when("the self-check runs", target_fixture="run")
def the_self_check_runs(capsys):
    return run_main(capsys, "--check")


@when(parsers.parse('the command line runs with "{argument}"'), target_fixture="run")
def the_command_line_runs(capsys, argument):
    return run_main(capsys, FIXTURE if argument == SAMPLE_SHEET_ARGUMENT else argument)


def run_main(capsys, argument):
    code = main([argument])
    captured = capsys.readouterr()
    return {"code": code, "output": captured.out, "errors": captured.err}


@then(parsers.parse('it exits with {code:d} and says "{start}"'))
def exits_and_says(run, code, start):
    assert run["code"] == code, run["errors"]
    assert run["output"].startswith(start), run["output"]


@then(parsers.parse('it exits with {code:d} and its errors say "{start}"'))
def exits_with_errors(run, code, start):
    assert run["code"] == code, run["output"]
    assert run["errors"].startswith(start), run["errors"]
    assert "Traceback" not in run["errors"]
