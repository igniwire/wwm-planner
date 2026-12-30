# Commands

Every command used to develop, test and release the tool. Run them from the repository root, in
a virtual environment with Python 3.10 or newer (`python3` on Linux and macOS, `python` on Windows).

## Setup

```
python -m venv .venv
source .venv/bin/activate               # Windows: .venv\Scripts\activate
pip install -e ".[test]"                # the package plus pytest, pytest-bdd, pytest-cov and pytest-xdist
```

## Tests

| Command | What it does |
|---|---|
| `python -m pytest -q` | The whole suite (features, unit, oracle, tools, project page). |
| `python -m pytest -q -n auto --dist loadgroup` | The same, on every core, as CI runs it. `loadgroup` keeps the tests that share a slow setup (`xdist_group`: a recalculated sheet, the verified sample) in one process, so it runs once. |
| `pip install -e ".[test,browser]"`, `playwright install chromium webkit`, then `python -m pytest -q tests/project_page` | The project page (`site/`): its HTML and, with Playwright, how it behaves in a browser. Without Playwright the browser tests are skipped; `WWM_REQUIRE_BROWSER=1` makes them fail instead. |
| `python -m pytest -q -n auto --dist loadgroup --cov=wwm_planner --cov-branch --cov-report=term-missing --cov-fail-under=90` | The suite with branch coverage, as CI runs it: fails under 90% (`docs/test-plan.md`, section 1). |
| `python -m pytest -q tests/steps/test_retune_rules.py` | One capability: each `features/<name>.feature` runs through `steps/test_<name>.py` (pytest does not collect a `.feature` path). |
| `python -m pytest -q -k "Helm"` | Only the scenarios and tests whose name contains the word. |
| `pip install -e ".[lint]"`, then `ruff check src tests tools` | The linter, as CI runs it (rules in `[tool.ruff]`, `pyproject.toml`); `--fix` sorts the imports and applies the safe fixes. |
| `python tests/make_eval_sheets.py` | Rebuilds the sheets of the conversation evals (`skill/wwm-planner/evals/<case>/files/`) from the sample: fills the template, breaks it where a case needs it, recalculates with LibreOffice and cleans the metadata. |
| `python tests/make_fixture.py` | Regenerates `tests/fixtures/sample_sheet_rev181.xlsx`. Its cells must not change: if they do, the oracle values change too. When only its internal dates changed, `git checkout -- tests/fixtures/sample_sheet_rev181.xlsx`. |

The oracle also runs on every `.xlsx` in `tests/fixtures/real/` (git-ignored).

## Mutation testing

mutmut does not run natively on Windows: use Linux, WSL or CI. Its settings are in
`[tool.mutmut]` in `pyproject.toml`; it works in `mutants/` (git-ignored).

| Command | What it does |
|---|---|
| `pip install "mutmut==3.8.*"` then `mutmut run ["wwm_planner.<group>.*"]` | Mutates the game rules (`domain/`, `retuning/`) and runs the fast tests against each mutant (`only_mutate` and `pytest_add_cli_args` in `pyproject.toml`; the whole package with the whole suite ran past GitHub's 6-hour limit). A pattern runs one group, as each CI job does: `domain`, `retuning.rules`, `retuning.libraries` or `retuning.outcomes`. A mutant 4 times slower than its tests plus 10 s is a timeout (`timeout_multiplier`, `timeout_constant`), and each is forked from a server that never ran the solver (`process_isolation = "forkserver"`: forked from the process that ran the suite, a mutant that solves again hangs). |
| `mutmut results` | Lists the mutants that survived. |
| `mutmut export-cicd-stats` | Writes `mutants/mutmut-cicd-stats.json`. |
| `python tools/mutation_score.py <mutmut-cicd-stats.json>...` | Prints the score and the counts as Markdown (target 80%); with one file per group, their counts are added and a missing one is named. |
| `gh workflow run mutation.yml` | Runs the mutation jobs in CI now (it also runs every Monday); the score of all groups is in the `score` job summary. |

The manual mutation check of `CLAUDE.md` still applies to every rule change: inject the bug,
confirm a test fails.

## Tools

| Command | What it does |
|---|---|
| `python -m wwm_planner <sheet.xlsx>` | Runs the optimizer on an exported sheet and prints the report. |
| `python -m wwm_planner --resize <sheet.xlsx> <new.xlsx> [--profiles N]` | Rebuilds the sheet with N profile slots (default: as many as it has) and the weapons and godstats of its `Catalog` tab, copying the player's data; stops and names any cell it would lose. Recalculate the new sheet before reading it. |
| `python -m wwm_planner --check` | Self-check: solves a small inventory whose answer is known and prints `Optimizer ready: wwm-planner <version> (Python, numpy, scipy, openpyxl versions)`. Exit 3 with an `Error: …` line on a missing library, a wrong answer or a solver that stops without one. Claude runs it at the start of every conversation. |
| `python -m wwm_planner --check <sheet.xlsx>` | Says the skill version, the sheet version and whether the sheet needs an update (the template changed after it). Claude runs it before changing a sheet. |
| `python tools/build_skill.py [output.zip]` | Builds the skill zip (default `dist/wwm-planner.zip`): `SKILL.md`, `LICENSE`, the blank template (`assets/wwm-planner-sheet.xlsx`) and a copy of the optimizer. Stops if the `SKILL.md` name or description is longer than claude.ai accepts (64 and 200 characters). |
| `python tools/build_template.py [output.xlsx]` | Writes the blank template from code (`adapters/xlsx_template.py`; default `template/wwm-planner-sheet.xlsx`). Clean it with `clean_xlsx.py` before committing; `tests/test_template_generator.py` fails until the committed template matches the code. |
| `python3 -I tools/clean_xlsx.py in.xlsx out.xlsx <words to check>` | Removes personal metadata from an `.xlsx` before it is committed and checks the words are gone. Exit code 1 when a word is still in the file. |

`"C:/Program Files/LibreOffice/program/python.exe" tests/libreoffice_recalculate.py <soffice> in.xlsx out.xlsx`
recalculates a sheet with LibreOffice (its own Python, which imports `uno`). LibreOffice's save
rewrites the whole file (the calculated-cell guard formula becomes `0`), so use the output to
check values, not to hand a sheet to a player; in claude.ai the xlsx skill's `recalc.py` writes
only the values into the original. To run the LibreOffice test locally, install LibreOffice (on Windows its own `python.exe` imports
`uno`; on Linux install `python3-uno`). `WWM_SOFFICE` and `WWM_LIBREOFFICE_PYTHON` point the test to
other locations.

## Conversation evals

The cases in `skill/wwm-planner/evals/` check Claude's behavior with the skill (`docs/test-plan.md`,
section 6). They are billed model runs, and expensive: about 60,000–130,000 tokens per case and
1.1 million for the 12 (2026-12-09), enough to use up the account's limit and stop the work.

**Never run them automatically or without the owner's explicit yes, given for that run.** Not in CI,
a hook, a scheduled task or a loop, and not as a step of another task: approving a release, a
`SKILL.md` text or an earlier run does not approve this one. Before asking, say which cases and
their estimated cost.

| What changed | What to propose |
|---|---|
| Code, docs, READMEs or the page | Nothing: the pytest suite is enough |
| A path or a clarifying sentence in `SKILL.md` | Nothing, or 1 case when in doubt |
| A rule or a step of `SKILL.md` | Only the 1 to 3 cases that cover it |
| The method as a whole, or a major release | The 12, once, at the end |

Run them last, with the text approved and the commits done, when the owner does not need Claude
right after. If a case fails, repeat that case, not the round.

| Command | What it does |
|---|---|
| `claude plugin eval skill/wwm-planner --scaffold --allow-tools Write,Edit,Bash` | Claude Code (2.1.269 or later) runs every case with and without the skill (about twice the cost above) and writes its report under `skill/wwm-planner/evals/results/` (git-ignored). |

With Claude Code, the skill-creator method also works: one run per case with the skill installed
from `dist/wwm-planner.zip`, outputs and grading under `skill/wwm-planner-workspace/`
(git-ignored), and its viewer to review each answer.

## CI and releases

The workflows are in `.github/workflows/` and run on GitHub once pushed.

| Workflow | When | What |
|---|---|---|
| `ci.yml` | every push and pull request, unless it changes only `site/` | The linter (`ruff`), and the suite on Linux and Windows, Python 3.10 and 3.14, on every core; branch coverage once, on Linux with 3.14 (fails under 90%); builds the skill zip. A newer push to a branch other than `main` cancels its run in progress. Another job installs LibreOffice 24.2 (the version in claude.ai) and runs `tests/test_sheet_in_libreoffice.py` with `WWM_REQUIRE_LIBREOFFICE=1`, so a missing LibreOffice fails instead of skipping. |
| `mutation.yml` | weekly, or `gh workflow run mutation.yml` | mutmut in 4 groups side by side, each stopping after 2 hours, then the `score` job adds their counts (information only: nothing fails below the target). |
| `pages.yml` | a push or pull request that changes `site/` or `tests/project_page/`, or `gh workflow run pages.yml` | Runs `tests/project_page` in Chromium and WebKit with `WWM_REQUIRE_BROWSER=1`. On `main`, when they pass, publishes `site/` on GitHub Pages (<https://igniwire.github.io/wwm-planner/>). Settings > Pages > Source must be "GitHub Actions". |
| `release.yml` | a pushed `v*` tag | Runs the suite and attaches `dist/wwm-planner.zip` to a GitHub release, with `docs/releases/<tag>.md` as its notes. |

To publish a release: set `__version__` in `src/wwm_planner/__init__.py` (`pyproject.toml` reads it), rebuild and clean the template (its Summary A2 has the version; if anything else in it changed, set `TEMPLATE_CHANGED_IN` too), write its notes in `docs/releases/v<version>.md` (English, then Spanish, for players), push, wait for CI, then tag:

```
git tag v0.1.0
git push origin v0.1.0
```

Once the release is published, update the version and the date in the heading "Decisions in force" of `CLAUDE.md`.

Before every push, check the tree for personal data (`CLAUDE.md`, ground rule 5).
