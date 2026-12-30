# wwm-planner — development guide

This repository (**wwm-planner**) holds the Claude skill **wwm-planner** and its tooling for planning gear builds in **Where Winds Meet**
when several builds share one inventory. This file is the context for working on the **tool itself**
(code, tests, docs). Playing the game with the skill happens elsewhere; do not mix the two.

## Project at a glance

| Part                                  | Path                                                     | Language                                                       |
| ------------------------------------- | -------------------------------------------------------- | -------------------------------------------------------------- |
| Skill (game rules and working method) | `skill/wwm-planner/SKILL.md`                             | Spanish (player-facing)                                        |
| Optimizer (full verification)         | `src/wwm_planner/` (package, `pyproject.toml`)           | English                                                        |
| Tests                                 | `tests/`                                                 | English                                                        |
| Blank spreadsheet template            | `template/wwm-planner-sheet.xlsx` (built from code: `tools/build_template.py`) | English (Claude fills it; Excel 2010 functions, LibreOffice 24.2) |
| Public docs                           | `README.md` (English) · `README.es.md` (neutral Spanish) | Both                                                           |
| Architecture docs                     | `docs/` (one per package, `test-plan.md`, `commands.md`) | English                                                        |
| Maintenance tools                     | `tools/`                                                 | English                                                        |
| Project page (GitHub Pages)           | `site/` (`index.html`, `es/index.html`, `assets/`; published by `pages.yml`) | Both (design and texts from the designer: do not change them) |

**Before touching code, read `docs/architecture.md` and the doc of the package you will change**
(`docs/domain.md`, `retuning.md`, `solving.md`, `verification.md`, `reporting.md`, `adapters.md`),
then the code. A code change updates its package doc in the same commit, and a new or changed
command updates `docs/commands.md`.

## Ground rules

1. **Everything technical is in English**: identifiers, docstrings, comments, error messages,
   test names, `.feature` files, technical docs and the optimizer's report. Claude reads the report
   and explains it to each player in their own language.
2. **Player-facing material keeps its language**: `SKILL.md` (except the frontmatter `description`,
   which is in English: it is what Claude reads to pick the skill) and the Spanish README. The
   spreadsheet is one English template (`Piece`, `Slot`, `Line R`…) that Claude fills from whatever
   the player brings. Map sheet headers to domain names **only inside the xlsx adapter**.
3. **The skill is the single source of game rules.** Do not duplicate rules in docs; code must
   implement them and tests must name the rule they check. If code and `SKILL.md` disagree, stop and
   ask the owner.
4. **Never change the skill's behavior without the owner's explicit approval.** Ask first, always.
5. **Anonymity**: this project is published under the alias **igniwire** (since 2026-12-09:
   another company is named intelliwire; earlier commits keep that name, by the owner's choice).
   - Never write a real name, real-life handle, location or personal account anywhere: code,
     fixtures, commits, docs, screenshots, issue text.
   - Commits use the alias and the GitHub noreply address. Set them per repository (not `--global`):
     `git config user.name "igniwire"` and `git config user.email "<id>+<login>@users.noreply.github.com"` (the GitHub login).
   - Clean metadata of every `.xlsx` before committing it: `python3 -I tools/clean_xlsx.py in.xlsx out.xlsx <words to check>`
     (exit code 1 when a word is still in the file).
   - Before every push, grep the tree for personal data.
6. **Retunes and relays in the game cannot be undone.** Every retune the tool proposes must say which
   library to use and its odds, and must be flagged "confirm in the in-game preview" when the line's
   history is unknown. The in-game preview always wins over the tool.
7. **The optimizer generates and explains options; the player decides.** It never decides for the
   player and never hides an option silently: whatever it discards must be explained by a rule the
   game enforces, and every deviation from the guide is shown (missing or extra lines, Crit or
   Precision short, a godstat lost, another profile made worse). The guide is always the target:
   the optimizer never relaxes it on its own; adjusting it is a conversation between the player and
   Claude, recorded in the sheet. The tool optimizes line counts, not probabilities: retune results
   are random and odds are information.

## Target architecture (approved)

```
src/wwm_planner/
  domain/         catalog.py (weapons and godstats: the lists that grow with patches)
                  lines.py (base lines, origin-only base lines, capped lines) · slots.py (armor)
                  piece.py · profile.py · variant.py · inventory.py   (immutable value objects)
                  counting.py      (diff against a guide, change count)
                  validation.py    (input checks) · errors.py (DataError, SolverError)
                  retune_flag.py   (why a soft rule flags an outcome)
  retuning/       libraries.py   Strategy: one class per library (Bellstrike, Silkbind, Bamboocut, Stonesplit)
                  rules.py       Specification: one class per retune rule, composable
                  outcomes.py    outcomes per line + library odds
  solving/        solver.py      interface (Strategy), candidates, effects on other profiles
                  alternatives.py        scores on seven dimensions, non-domination, ranking
                  milp_solver.py         production solver (scipy MILP)
                  brute_force_solver.py  reference solver, used by tests to cross-check
  verification.py BuildVerifier service: alternatives per profile, shared-piece conflicts
  reporting.py    Presenter: turns results into the report text
  adapters/       repository.py       InventoryRepository interface
                  xlsx_repository.py  Repository + Adapter for the exported sheet
                  xlsx_template.py    Builder: the blank sheet from code (any profile count and catalog)
                  sheet_schema.py     names and places of the sheet: tabs, headers, values, sizes
                  sheet_layout.py · sheet_formulas.py · sheet_look.py   what the builder writes with
                  sheet_texts.py      the words the sheet shows
                  sheet_version.py    the version a sheet carries, and whether it needs an update
                  xlsx_resize.py      --resize: rebuild a player's sheet, copy every cell they wrote
                  memory_repository.py  in-memory repository for tests
  self_check.py   known small inventory: python -m wwm_planner --check proves the optimizer runs
  __main__.py     command line: python -m wwm_planner <sheet.xlsx> | --check [sheet.xlsx] | --resize
tests/
  features/       *.feature (pytest-bdd)
  steps/          step definitions, Test Data Builders (a_piece().in_slot("Bracer")...)
  unit/           property-based and brute-force cross-checks (plain pytest)
  fixtures/       sheet snapshots (.xlsx) + generator
```

Patterns and why:

| Concern                 | Pattern                      | Reason                                                               |
| ----------------------- | ---------------------------- | -------------------------------------------------------------------- |
| Piece, Profile, Variant | Value Objects                | Immutable domain; no accidental mutation                             |
| Libraries               | Strategy                     | Each library knows what it can roll; adding one touches nothing else |
| Retune rules            | Specification                | One class per rule, testable alone; the rule list documents the game |
| Solver                  | Strategy behind an interface | MILP in production, brute force as test oracle                       |
| Data source             | Repository + Adapter         | Sheet details stay in one place                                      |
| Verification            | Service                      | Orchestrates; knows nothing about Excel or scipy                     |
| Report                  | Presenter                    | Output format separate from logic                                    |
| Test data               | Test Data Builder            | Readable steps and tests                                             |

## Clean code rules

- Small functions with one responsibility; names that say what they do (no abbreviations).
- No magic numbers: tie-break weights and limits are named constants with a comment explaining them.
- Type hints everywhere; custom exceptions (`DataError`) with messages that tell the
  user what to fix.
- No duplicated logic; no dead code; no commented-out code.
- Domain code never imports scipy, openpyxl or pytest.

## Testing strategy

- **Gherkin (`tests/features`, pytest-bdd)**: retune rules, piece limits, library recommendation,
  the oracle against the sheet, edge cases (bad data) and regressions. Write scenarios so a player can
  read them as game rules. Use `Scenario Outline` + `Examples` for rule tables.
- **Plain pytest (`tests/unit`)**: properties checked on every run (8 pieces, 40 lines, Crit and
  Precision short counted and never hidden, never worse than today, priority never changes a result) and the brute-force
  cross-check on random small inventories.
- **Oracle**: the line count must match the sheet's `Summary` tab. Any `.xlsx` dropped in
  `tests/fixtures/real/` (git-ignored: it contains a player's data) runs the oracle too.
- **Conversation evals** (`skill/wwm-planner/evals/`): billed and expensive. **Never run them
  automatically or without the owner's explicit yes for that run**, with the cases and the
  estimated cost stated first. When to propose them: `docs/commands.md`, "Conversation evals".
- **Mutation check**: after changing a rule, inject the bug on purpose and confirm a test fails.
  Watch for tests that fail for the wrong reason (example below).
- Setup: in a virtual environment, `pip install -e ".[test]"` (pytest, pytest-bdd, pytest-cov),
  then `python3 -m pytest -q`. Every command (coverage as CI runs it, the fixture generator,
  mutation, tools, release) is listed in `docs/commands.md`.
- CI (`.github/workflows/`): `ci.yml` runs the suite on
  Linux and Windows, Python 3.10 and 3.14 (branch coverage on one of them: fails under 90%), on every push and pull request that
  changes more than `site/`, checks the skill zip
  builds, and recalculates the template in LibreOffice 24.2 (the version in claude.ai); `mutation.yml` runs mutmut on the game rules (`domain/`, `retuning/`) with the fast tests, weekly and on demand, in 4 groups side by side capped at 2 hours each (score of all groups in the `score` job summary, information
  only); `pages.yml` tests `site/` in a browser and publishes it from `main`; `release.yml` attaches `dist/wwm-planner.zip` to a GitHub release when a `v*` tag is pushed.

## Current state (2026-12-30, v0.1.5 published; 0.1.6 ready, not published)

- The code is in `src/wwm_planner/` with the architecture above, in English; **663 tests**
  (pytest and pytest-bdd, in English), plus one oracle case per real sheet in `tests/fixtures/real/`; the browser tests of the project page need Playwright and are skipped without it. The fixture
  generator and `tools/` are in English too (task 3). Mutation checks were
  run for every retune rule and tie-break weight.
- Findings already encoded in the code and tests:
  - Retune rules are hard (the game never rolls it: not offered) or soft (it may not roll:
    offered, flagged "confirm in the in-game preview" with its reason). Soft: a line
    already in lines 2–5, outcomes recorded as retuned out, an incomplete R-line history, the
    Helm/Chest limit (1 Max Phys, 1 Power; a path Max may also be there). The general "max 2 Max
    Phys, max 3 Max Phys+Power" limit is implied by distinct lines 2–5 and is not a rule in code.
    No confidence level (owner decision, 2026-12-09): the in-game preview shows for certain what
    cannot roll, so Claude shows flagged outcomes as possible, with their reason, never advises
    against them, and asks for the preview. Library odds stay. Two old test cases passed for the wrong reason
    (duplicate lines), which is why mutation checks matter.
  - Shared pieces (owner decision, 2026-11-30): priority is information, not a lock. Every
    profile is solved with the whole inventory; each retune states how it changes every other
    profile that equips the piece today ("also improves", "makes … worse", a → b), and pieces
    the alternatives A configure differently are listed as conflicts. The player decides.
  - Alternatives (owner decision, 2026-11-30): up to 5 non-dominated options per profile on
    seven dimensions (guaranteed and possible changes, pieces moved, godstat lines lost,
    Crit/Precision short, changes added to others, flagged retunes); the best on each first.
    Crit, Precision and godstats are dimensions, not constraints: a short option is listed with
    a label. The completeness cross-check compares the solver with brute force.
  - Tie-break between equal scores: no retune that makes another profile worse, then no flagged
    outcome, then no retune at all, then retunes that also improve another profile (owner
    decision, 2026-12-02: without it the solver picked among exact ties arbitrarily).
  - Another path Max may roll on a piece that already has one; a path Min never comes from a
    retune (no library lists it).
  - Library odds are a range when outcomes are flagged: e.g. Bracer P line 5 → Max Phys is
    1 in 4–5 with Silkbind vs 1 in 5–6 with Bellstrike.
  - The sheet (owner decision, 2026-12-02): one English template, `template/wwm-planner-sheet.xlsx`.
    The player brings data in any form; Claude fills the template with openpyxl, recalculates it
    with LibreOffice (the xlsx skill's `recalc.py` in claude.ai, which keeps the guard) and hands
    it back; the player checks it. Formulas: nothing newer than Excel 2010 (no `_xlfn.`: TEXTJOIN
    gave #NAME? in the owner's Excel), nothing LibreOffice 24.2 lacks (the claude.ai version), no
    dynamic arrays. `tests/test_sheet_in_libreoffice.py` checks it; a CI job runs it. The reader
    needs computed values (profile names in Guides and Inventory headers are formulas) and says
    to recalculate a sheet that lacks them. The skill zip carries the template as
    `assets/wwm-planner-sheet.xlsx`. Scope (owner, 2026-12-03): 8 example profiles (Summary
    A4:A11) the player writes over; a slot whose name is cleared shows blank cells everywhere, so
    fewer profiles give no errors (checked in LibreOffice with 5). No extra slots (being
    reconsidered: see task 7).
  - The reader is strict where a wrong reading would cost a retune: Relay must be Yes, No or
    Origin; a profile box must be a real checkbox (text, even TRUE, stops the reading); two
    profiles with the same name in Summary stop it too.
  - Builds on hold (2026-12-29): `Yes` in the Summary column `On hold` (`No`, empty or no column:
    active; anything else stops the reading). The solver proposes no retunes for that profile, the
    report says so and `--resize` keeps it. Its pieces stay available to the others.
  - Sheet version (2026-12-29): Summary A2 carries it since 0.1.4, and the sheet is handed over as
    `wwm-planner-sheet-v<version>.xlsx`. The report starts with a notice, never a stop, when the
    template changed after the sheet was made; `--check <sheet.xlsx>` says the same before a
    change. When the template changes, set `TEMPLATE_CHANGED_IN` (`adapters/sheet_version.py`).
  - Formless (owner decision, 2026-12-30): a path wildcard, the same for Max and Min. In the game
    it adds to the path of the martial art in use and changes on weapon switch (in-game text of Max
    Formless Attack). The tool counts each line once, so it counts as the Max or Min of the build's
    path (Summary column `Path`: Bellstrike, Silkbind, Bamboocut or Stonesplit), which the player
    chooses; with weapons of two paths, the main weapon's. One piece can count differently in two
    builds. It is never a path of its own nor tied to Stonesplit, and has no Guides row. A path that matters and
    is missing stops the reading: it is asked for, never supposed. `--resize` moves the counts of
    older sheets once their `Path` is written.
  - Exported sheets (2026-12-30): a sheet that goes through another program (probably Google Sheets)
    comes back with `History_` and a hidden tab copying the dropdowns' options, named in the player's
    language. `--resize` undoes both, and the reader ignores them; `tests/exported_sheet.py` makes
    those changes. Test any new tab or dropdown through it.
  - `SolverError` (2026-12-28): a solver that stops without an answer is an error (exit 3), never
    "no more options", which would hide alternatives.
  - Pieces from a video (owner decision, 2026-12-29): instructions in `SKILL.md` only, no script
    in the package; Claude uses the tools of its environment.
  - Guard tests: `test_architecture.py` (layer imports, score dimensions in step),
    `test_skill_names_the_template.py` (SKILL.md uses the template's column names and profile slots),
    `test_workflows.py` (Node 24 actions, mutation job limits, every test mutmut runs finds its
    files). mutmut mutates only `domain/` and `retuning/` against the fast tests.
  - New piece names use the English slot (Disc · J+H+T+W, Helm D, SEARCH [piece] for [build]);
    existing names stay until the player changes them (owner, 2026-12-02).
  - PvP profiles (owner decision, 2026-12-03): a PvP profile is a profile like any other; its
    guide is the player's goal. Nothing is derived from a PvE profile: an empty guide column stops
    the reading and Claude asks for the guide. PvP attunements stay with the player (each class
    uses them differently).
- Known limitations: the R-line history is often incomplete (sheet column `Excluded in R`: empty or "?"
  for unknown, "none" for nothing else rolled; it is not yet in the player's sheet).

## First tasks

1. ~~Refactor into the target architecture above, translating identifiers, messages and the report to
   English. Keep behavior identical: the suite must stay green at every step.~~ Done (2026-11-30).
2. ~~Follow the test plan in `docs/test-plan.md`: add pytest-bdd and move the tests to one `.feature`
   per capability, tagged with the `SKILL.md` rule IDs of its traceability matrix.~~ Done (2026-12-01).
3. ~~Translate `tools/limpiar_xlsx.py` (now `tools/clean_xlsx.py`) and the fixture generator.~~ Done (2026-12-02).
4. ~~Add GitHub Actions CI.~~ Done (2026-12-02); it runs once the owner pushes.
5. ~~English version of the spreadsheet template, built from the Spanish one by
   `tools/translate_template.py`; the xlsx adapter reads both; `SKILL.md` ("Hoja sugerida")
   says which values to write in the English sheet.~~ Done (2026-12-02). Superseded the same day
   (owner decision): one English template that Claude fills and recalculates with LibreOffice in
   claude.ai; the Spanish template, the translator and the Spanish reading are gone.
6. Pending owner decisions (ask, do not assume): add the `Excluded in R` column to the sheet
   (later, owner 2026-12-09). Decided: `SKILL.md` runs the optimizer bundled by
   `tools/build_skill.py` (2026-11-30); repository topics added by the owner (2026-12-09);
   donations through GitHub Sponsors and probably Cafecito, being set up (2026-12-09): until Sponsors
   approves the profile there is no `.github/FUNDING.yml` and the page's donation request is
   `hidden` (its Support section shows the free ways to help); the project page is in `site/`, from
   the designer's package (2026-12-09, redesigned 2026-12-30).
7. Generic weapons and godstats (found 2026-12-07 in claude.ai: a Sword + Spear build could not be
   loaded; there is no Sword slot, no `Sword %` line, and the owner already uses the 8 profiles).
   Weapons and godstats were listed by hand in the code, the template (`Dropdown options`, Guides
   rows, fixed formula ranges) and `SKILL.md`; a new weapon needed a release.
   Decided (owner, 2026-12-08): weapon % lines are multipliers like any other godstat (All Martial,
   DMG vs Boss…): each is its own line, and each build's guide says which it wants; one that the
   guide does not ask for is an extra line. So a weapon needs no link to its % line.
   Approved (owner, 2026-12-08): the modular path. Game rules stay in code and `SKILL.md`; the
   lists that grow with patches (weapons, godstats) live in the sheet's catalog tab, read by the
   optimizer; a bundled command resizes the sheet (more profiles, more catalog lines) with
   formulas generated from code. Initial weapons: the 5 of today plus Sword, Dual Blades, Rope
   Dart, Heng Blade, Dual Spears and Gauntlets; godstats: today's plus `Art of Sword DMG Boost`
   (the only confirmed weapon % name). Order: R1 `domain/catalog.py` (done: `DEFAULT_CATALOG` is
   today's lists; slot kind and godstat derived from the fixed armor slots and base lines),
   R2 `adapters/xlsx_template.py` (done: builds today's template cell by cell; the committed
   template is its output), S1 the `Catalog` tab (done: the builder writes it instead of the hidden
   `Dropdown options`; the reader reads it, or uses `DEFAULT_CATALOG` for a sheet without it),
   S2 `--resize` (done: `adapters/xlsx_resize.py`; a cell with no place stops it, named),
   S3 the new weapons (done: the template and `DEFAULT_CATALOG` list the 11 weapons and
   `Art of Sword DMG Boost`; tests that add a weapon to the Catalog use a made-up Halberd),
   S4 a Sword + Spear build end to end (done: `test_sheet_in_libreoffice.py`), and the approved
   `SKILL.md` text (done, 2026-12-08). Task 7 is complete; the owner updates the skill zip in
   claude.ai. Approved names (owner, 2026-12-08): tab `Catalog`
   replaces `Dropdown options`, columns `Slot`·`Kind` (`Armor` fixed on top, `Weapon` below) and
   `Line`·`Kind` (`Base` fixed on top, `Godstat` below), plus Relay and Status; command
   `python3 -m wwm_planner --resize <in.xlsx> <out.xlsx> --profiles N`; new weapons Sword, Dual
   Blades, Rope Dart, Heng Blade, Dual Spears, Gauntlets (Drum keeps its name). The `SKILL.md`
   text is approved too (lines on godstats, origin-only lines and slots point to Catalog; a new
   «Catalog» bullet: add a weapon or godstat only from an in-game screenshot with the exact name
   and the player's yes, never guess a name, then `--resize`; «Carga inicial» uses `--resize
   --profiles N` when there are more profiles than slots). Apply it with the features.
