# History

What was done and why, for whoever wants the background. Nothing here is needed to work on the code,
and names in it may be gone: the current state is in `CLAUDE.md` and the other docs.

## Finished tasks

1. ~~Refactor into the target architecture of `docs/architecture.md`, translating identifiers, messages and the report to
   English. Keep behavior identical: the suite must stay green at every step.~~ Done (2026-11-30).
2. ~~Follow the test plan in `docs/test-plan.md`: add pytest-bdd and move the tests to one `.feature`
   per capability, tagged with the `SKILL.md` rule IDs of its traceability matrix.~~ Done (2026-12-01).
3. ~~Translate `tools/limpiar_xlsx.py` (now `tools/clean_xlsx.py`) and the fixture generator.~~ Done (2026-12-02).
4. ~~Add GitHub Actions CI.~~ Done (2026-12-02).
5. ~~English version of the spreadsheet template, built from the Spanish one by
   `tools/translate_template.py`; the xlsx adapter reads both; `SKILL.md` ("Hoja sugerida")
   says which values to write in the English sheet.~~ Done (2026-12-02). Superseded the same day
   (owner decision): one English template that Claude fills and recalculates with LibreOffice in
   claude.ai; the Spanish template, the translator and the Spanish reading are gone.
6. Generic weapons and godstats (found 2026-12-07 in claude.ai: a Sword + Spear build could not be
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
   `SKILL.md` text (done, 2026-12-08). This task is complete; the owner updates the skill zip in
   claude.ai. Approved names (owner, 2026-12-08): tab `Catalog`
   replaces `Dropdown options`, columns `Slot`·`Kind` (`Armor` fixed on top, `Weapon` below) and
   `Line`·`Kind` (`Base` fixed on top, `Godstat` below), plus Relay and Status; command
   `python3 -m wwm_planner --resize <in.xlsx> <out.xlsx> --profiles N`; new weapons Sword, Dual
   Blades, Rope Dart, Heng Blade, Dual Spears, Gauntlets (Drum keeps its name). The `SKILL.md`
   text is approved too (lines on godstats, origin-only lines and slots point to Catalog; a new
   «Catalog» bullet: add a weapon or godstat only from an in-game screenshot with the exact name
   and the player's yes, never guess a name, then `--resize`; «Carga inicial» uses `--resize
   --profiles N` when there are more profiles than slots). Apply it with the features.

Also decided along the way: `SKILL.md` runs the optimizer bundled by `tools/build_skill.py`
(2026-11-30); the repository topics were added by the owner (2026-12-09); the project page in `site/`
comes from the designer's package (2026-12-09, redesigned 2026-12-30).

On 2026-12-30 a review of the whole project led to a clean-up without behavior changes, except one
fix: a guide count that is not a whole number stops the reading. The sheet's names went to
`sheet_schema.py`, the template builder was split by concern, repeated test cases went away and ruff
was added.

## Coverage and mutation figures

| Axis | Measure | Target | Baseline (2026-11-30) |
|---|---|---|---|
| Requirements | implemented `SKILL.md` rules with at least one scenario (section 2) | 100% | every capability the optimizer implements has its `.feature` (2026-12-01) |
| Code | branch coverage, `pytest --cov=wwm_planner --cov-branch` (CI fails below the target) | ≥ 90% | **97%** (801 statements, 180 branches); **97%** after phase 5 (2026-12-01: 1047 statements, 216 branches; `__main__.py` now runs in a subprocess, which coverage does not follow); **98%** on 2026-12-07 (1101 statements, 212 branches) |
| Mutation | `mutmut` score | ≥ 80% | 100% on 2026-12-09 (357 mutants: 356 killed, 1 timeout, 0 survivors; the first run of the day had 31 survivors, killed by tests added that day or removed as dead fields). mutmut does not run on Windows; it runs in CI (Linux), weekly and on demand (`.github/workflows/mutation.yml`), and the score is in the job summary. It mutates the game rules (`domain/`, `retuning/`) against the fast tests, in 4 groups that run side by side and stop after 2 hours each: the whole package with the whole suite ran past GitHub's 6-hour limit (2026-12-02), and the rules in one job past 2 hours (2026-12-08: 112 timeouts at mutmut's default limit) |

Uncovered branches at baseline (since covered by the data-validation and adapter features, except
the branches that no longer exist):
no profiles, unknown guide rows, negative guide values, a profile without exactly 2 weapons
(`domain/validation.py`); file not found, missing tab, `Summary` without profiles, profile without
a guide (`adapters/xlsx_repository.py`); `MemoryRepository` (unused until the `.feature` files);
the "dropping a godstat" report line; no solution while computing an alternative; a slot with no
piece; one command-line error branch.

## Migration of the tests

The plain-pytest suite (129 tests plus one oracle case per real sheet) was the baseline; nothing
was deleted until its replacement passed. Migration finished in step 5.6 (2026-12-01).

| Today | Moves to |
|---|---|
| `test_rules.py` | `retune_rules.feature`, `library_recommendation.feature`, `game_fidelity.feature` |
| `test_edge_cases.py` | `data_validation.feature`, `xlsx_adapter.feature`; the unreachable-Crit case stays (sample sheet) |
| `test_oracle.py` | stays (end-to-end regression) |
| `test_properties.py` | `tests/unit/` |
| `test_brute_force_cross_check.py` | `tests/unit/` (plus the alternatives completeness test) |
| `test_regressions.py` | reader and report regressions moved to `xlsx_adapter.feature` and `report_content.feature`; two solver regressions on the sample sheet stay |
| `test_build_skill.py` | stays (packaging) |

Tests of today's priority lock (`test_lower_priority_does_not_change_higher_priority_pieces`,
`test_lower_priority_profile_cannot_retune_a_piece_a_higher_one_kept`, the tie-break regressions)
and of the rules that become soft (`AtMostOnePathMax`, `AtMostOnePathMin`,
`MaxPhysAndPowerLimit`) are replaced, in the same commit, by the scenarios of the new behavior.
