"""The CI settings that keep the workflows running: actions that do not run on the deprecated
Node 20, and a mutation run that fits in GitHub's limits (the whole package with the whole suite
ran past the 6-hour limit, run 46935052747)."""
import re
from pathlib import Path

import pytest
from fixture_paths import HERE

REPOSITORY = Path(HERE).parent
WORKFLOWS = sorted((REPOSITORY / ".github" / "workflows").glob("*.yml"))
# The first major version of each action that runs on Node 24.
FIRST_NODE_24_MAJOR = {"actions/checkout": 5, "actions/setup-python": 6, "actions/upload-artifact": 5}
GITHUB_JOB_LIMIT_MINUTES = 360
MUTATED_PATHS = ["src/wwm_planner/domain/*", "src/wwm_planner/retuning/*"]
SLOW_TESTS = ["tests/unit/test_brute_force_cross_check.py", "tests/test_sheet_in_libreoffice.py",
              "tests/test_build_skill.py"]


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda path: path.name)
def test_no_action_runs_on_node_20(workflow):
    used = re.findall(r"uses:\s*([\w-]+/[\w-]+)@v(\d+)", workflow.read_text(encoding="utf-8"))
    too_old = [f"{action}@v{major}" for action, major in used
               if int(major) < FIRST_NODE_24_MAJOR.get(action, 0)]
    assert used and too_old == []


def test_the_mutation_job_stops_well_before_github_limit():
    text = (REPOSITORY / ".github" / "workflows" / "mutation.yml").read_text(encoding="utf-8")
    [minutes] = re.findall(r"timeout-minutes:\s*(\d+)", text)
    assert int(minutes) < GITHUB_JOB_LIMIT_MINUTES


@pytest.fixture(scope="module")
def mutmut_settings():
    tomllib = pytest.importorskip("tomllib")   # Python 3.11+
    return tomllib.loads((REPOSITORY / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["mutmut"]


def test_mutmut_mutates_only_the_game_rules(mutmut_settings):
    assert mutmut_settings["only_mutate"] == MUTATED_PATHS


def test_mutmut_leaves_out_the_slow_tests_and_they_still_exist(mutmut_settings):
    """A renamed test file would silently undo its exclusion and slow the run down again."""
    ignored = [argument.removeprefix("--ignore=") for argument in mutmut_settings["pytest_add_cli_args"]
               if argument.startswith("--ignore=")]
    assert set(SLOW_TESTS) <= set(ignored)
    assert [path for path in ignored if not (REPOSITORY / path).exists()] == []
