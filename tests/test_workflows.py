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
FIRST_NODE_24_MAJOR = {"actions/checkout": 5, "actions/setup-python": 6, "actions/upload-artifact": 5,
                       "actions/download-artifact": 7, "actions/upload-pages-artifact": 5,
                       "actions/deploy-pages": 5}
GITHUB_JOB_LIMIT_MINUTES = 360
MUTATED_PATHS = ["src/wwm_planner/domain/*", "src/wwm_planner/retuning/*"]
# What mutmut copies into mutants/ besides also_copy: a test reading anything else fails there.
MUTMUT_ALWAYS_COPIES = {"src", "tests", "pyproject.toml"}
# A path a test reads from the repository root: Path(HERE).parent / "x", os.pardir, "x" or REPOSITORY / "x".
REPOSITORY_PATH = re.compile(r'(?:parent\s*/\s*|os\.pardir,\s*|REPOSITORY\s*/\s*)"([^"]+)"')
SLOW_TESTS = ["tests/unit/test_brute_force_cross_check.py", "tests/test_sheet_in_libreoffice.py",
              "tests/test_build_skill.py"]


def test_the_workflows_are_found():
    """The next test is parametrized on them: with none it would be skipped, not failed."""
    assert WORKFLOWS


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda path: path.name)
def test_no_action_runs_on_node_20(workflow):
    used = re.findall(r"uses:\s*([\w-]+/[\w-]+)@v(\d+)", workflow.read_text(encoding="utf-8"))
    too_old = [f"{action}@v{major}" for action, major in used
               if int(major) < FIRST_NODE_24_MAJOR.get(action, 0)]
    assert used and too_old == []


MUTATION_WORKFLOW = REPOSITORY / ".github" / "workflows" / "mutation.yml"


def test_the_current_version_has_its_release_notes():
    """release.yml publishes docs/releases/<tag>.md as the release's notes: without the file, the
    release job fails after the tag is pushed."""
    from wwm_planner import __version__
    notes = REPOSITORY / "docs" / "releases" / f"v{__version__}.md"
    assert notes.is_file() and "wwm-planner.zip" in notes.read_text(encoding="utf-8")
    assert '--notes-file "docs/releases/$GITHUB_REF_NAME.md"' in (
        REPOSITORY / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")


def test_the_project_page_is_published_only_from_main_and_after_its_tests():
    workflow = (REPOSITORY / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    jobs = dict(re.findall(r"^  (\w+):\n((?:    .*\n|\n)+)", workflow.split("\njobs:\n")[1], re.MULTILINE))
    assert "tests/project_page" in jobs["test"] and 'WWM_REQUIRE_BROWSER: "1"' in jobs["test"]
    assert "needs: test\n" in jobs["build"] and "github.ref == 'refs/heads/main'" in jobs["build"]
    assert "needs: build\n" in jobs["deploy"]


def test_the_mutation_jobs_stop_well_before_github_limit():
    minutes = re.findall(r"timeout-minutes:\s*(\d+)", MUTATION_WORKFLOW.read_text(encoding="utf-8"))
    assert minutes and all(int(limit) < GITHUB_JOB_LIMIT_MINUTES for limit in minutes)


def test_every_mutated_module_is_in_one_group_of_the_mutation_run():
    """The run is split in groups (mutmut run "wwm_planner.<group>.*"): a module in no group,
    such as a new file in retuning/, would never be mutated, and one in two would run twice."""
    [groups] = re.findall(r"group:\s*\[([^\]]+)\]", MUTATION_WORKFLOW.read_text(encoding="utf-8"))
    groups = [group.strip() for group in groups.split(",")]
    package = REPOSITORY / "src" / "wwm_planner"
    modules = [path.relative_to(package).with_suffix("").as_posix().replace("/", ".")
               for folder in ("domain", "retuning") for path in (package / folder).glob("*.py")
               if path.name != "__init__.py"]
    in_groups = {module: [group for group in groups if f"{module}.".startswith(f"{group}.")]
                 for module in modules}
    assert modules and {module: found for module, found in in_groups.items() if len(found) != 1} == {}


@pytest.fixture(scope="module")
def mutmut_settings():
    tomllib = pytest.importorskip("tomllib")   # Python 3.11+
    return tomllib.loads((REPOSITORY / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["mutmut"]


def test_mutmut_mutates_only_the_game_rules(mutmut_settings):
    assert mutmut_settings["only_mutate"] == MUTATED_PATHS


def test_mutmut_forks_each_mutant_from_a_server_that_never_ran_the_solver(mutmut_settings):
    """Forked from the process that ran the suite, a mutant that solves again hangs on the MILP
    solver's threads and is counted as a timeout, not as killed by the test that fails."""
    assert mutmut_settings["process_isolation"] == "forkserver"


def test_mutmut_leaves_out_the_slow_tests_and_they_still_exist(mutmut_settings):
    """A renamed test file would silently undo its exclusion and slow the run down again."""
    ignored = [argument.removeprefix("--ignore=") for argument in mutmut_settings["pytest_add_cli_args"]
               if argument.startswith("--ignore=")]
    assert set(SLOW_TESTS) <= set(ignored)
    assert [path for path in ignored if not (REPOSITORY / path).exists()] == []


def test_every_test_mutmut_runs_finds_the_files_it_reads(mutmut_settings):
    """mutmut runs the tests in a copy of the repository with only src/, tests/, pyproject.toml
    and also_copy: a test that reads anything else (as .github/ once was) stops the whole run
    before any mutant is tested."""
    copied = MUTMUT_ALWAYS_COPIES | {path.rstrip("/") for path in mutmut_settings["also_copy"]}
    ignored = {argument.removeprefix("--ignore=") for argument in mutmut_settings["pytest_add_cli_args"]
               if argument.startswith("--ignore=")}
    tests = REPOSITORY / "tests"
    missing = {f"{path.relative_to(REPOSITORY).as_posix()}: {top}"
               for path in tests.rglob("*.py") if path.relative_to(REPOSITORY).as_posix() not in ignored
               for top in REPOSITORY_PATH.findall(path.read_text(encoding="utf-8")) if top not in copied}
    assert missing == set()
