# Optimizer tests

```
pip install -e ".[test]"
python3 -m pytest -q
```

Coverage as CI runs it, mutation testing and the other commands are in `docs/commands.md`.

The suite follows `docs/test-plan.md`: one `.feature` per capability in `features/`, its steps
and the Test Data Builders (`steps/builders.py`) in `steps/`, and properties and cross-checks in
`unit/`. Each scenario is tagged with the `SKILL.md` rule it checks (`@R-COUNT-01`, see the
traceability matrix).

Shared helpers at the top of `tests/`, importable from every folder: `fixture_paths.py` (the
sample sheet, the blank template, real sheets), `matching_build.py` (a build whose pieces match
a guide), `template_filling.py` (fills the template the way Claude does), `tool_scripts.py` (imports a script of `tools/`), `exported_sheet.py` (changes a sheet the way another spreadsheet program does) and
`template_comparison.py` (compares two workbooks cell by cell, with look and validations).

| File | What it checks |
|---|---|
| `features/line_counting.feature` | Line counting against the guide. |
| `features/retune_rules.feature` | What a retune can roll: hard rules (never offered) and soft rules (offered, flagged). |
| `features/library_recommendation.feature` | Which library to use and its odds. |
| `features/game_fidelity.feature` | Every recorded in-game preview, as a scenario. |
| `features/alternatives.feature` | Non-dominated alternatives, their scores and labels. |
| `features/priority_and_shared_pieces.feature` | Priority as information; effects on other profiles; shared-piece conflicts. |
| `features/report_content.feature` | The report's lines: header, odds, flags, swaps, counts, labels. |
| `features/data_validation.feature` | Bad data stops with a message that says what to fix. |
| `features/xlsx_adapter.feature` | Reading the sheet (its `Catalog` tab too), its errors, and the command line. |
| `features/sheet_resize.feature` | `--resize`: the sheet rebuilt with more profile slots and its `Catalog`'s lists, every player cell copied or named. |
| `test_oracle.py` | The tool's count matches the sheet's `Summary` tab (changes, extra and missing). |
| `unit/test_properties.py` | What every result must satisfy: 8 pieces and 40 lines, never worse than today, guaranteed changes count no retune, the priority order changes nothing. |
| `unit/test_brute_force_cross_check.py` | On small random inventories, the solver finds every non-dominated alternative that brute force finds. |
| `unit/test_value_objects.py`, `unit/test_counting.py` | Catalog, Profile and Inventory keep their own immutable copies; `diff` and `changes` on their own, unbalanced totals included. |
| `unit/test_ranking.py`, `unit/test_tie_break.py`, `unit/test_metamorphic.py` | Ranking of alternatives, tie-break between equal scores, metamorphic retune checks. |
| `test_edge_cases.py` | Edge cases of the sample sheet that are not bad data. |
| `test_regressions.py` | Solver bugs that happened once and must not come back. |
| `test_build_skill.py` | The skill zip holds `SKILL.md`, the blank template and a copy of the optimizer that runs from `scripts/`; every `assets/` or `scripts/` file `SKILL.md` names is in it; it is reproducible. |
| `test_mutation_score.py` | `tools/mutation_score.py` computes the mutmut score shown in the CI summary. |
| `test_template_generator.py` | The committed template is exactly what `build_workbook()` builds; the builder's lists are the default catalog's and the reader's; a formula over Excel's limit is refused. |
| `test_template_layout.py` | The blank template shows what the player writes (white, lime) and what is calculated (light grey, refuses typing), in igniwire's palette with a text colour per fill; tab colors. The same checks run on a copy filled the way Claude fills it (`template_filling.py`). |
| `test_sheet_in_libreoffice.py` | The template as Claude uses it in claude.ai: filled with openpyxl, recalculated with LibreOffice 24.2 (`libreoffice_recalculate.py`), no formula error, the optimizer reads the recalculated sheet as written (checked against `make_fixture.py`'s data), Summary counts the optimizer's changes, extra and missing lines, each build lists its pieces and pending steps (a step for two profiles, "For" separated by comma and space, shows under both and nowhere else), a sheet with 5 profiles (3 slots without a name) has no formula error and blank unused slots, a Sword + Spear build (Art of Sword DMG Boost) is read and verified end to end, a sheet resized to 12 slots reads and counts like the original, and a LibreOffice that dies while starting fails at once. Skipped without LibreOffice. |
| `test_architecture.py` | Each layer of `docs/architecture.md` imports only what it may (the domain nothing else, the game rules only the domain, only the adapters read files); the score's dimensions are listed, named in the report and searched by the solver alike. |
| `test_skill_names_the_template.py` | `SKILL.md` names the sheet's columns as the English template writes them (no old Spanish column name), and the profile slots it names (Summary A4:A11) are the template's example names. |
| `project_page/test_page_html.py` | The project page as written: both languages have the same elements and sections, no broken link or missing file, nothing loaded from other sites, no donation request without a platform, and the steps shown without the animations are theirs. |
| `project_page/test_page_in_browser.py` | The project page in Chromium (and the basics in WebKit): it fits four screens, the language is kept, keyboard, the requests to the Bookkeeper (written, copied, read without JavaScript), scenes that end, no JavaScript, reduced motion, no console error. Skipped without Playwright. |
| `test_workflows.py` | The workflows use no action that runs on Node 20; the project page is published only from `main` and after its tests; the mutation job stops well before GitHub's 6-hour limit; mutmut mutates only the game rules and leaves out slow test files that still exist. |
| `test_docs.py` | The docs name only tests that exist, and each rule of the test plan is tagged in the features it names. |
| `test_clean_xlsx.py` | `tools/clean_xlsx.py` removes personal metadata, keeps cell content and reports words left in the file. |

## Testing with your own sheet

Export the sheet as `.xlsx` and put it in `tests/fixtures/real/`. The oracle test picks it up and compares the tool's count with your sheet's `Summary` tab. The sheet must hold computed values: open and save it in a spreadsheet, or recalculate it with LibreOffice (`libreoffice_recalculate.py`).

To tell the optimizer what already rolled on each R line, add a column **`Excluded in R`** to the `Inventory` tab with the outcomes that already rolled, comma-separated. Listed outcomes are not removed: they are flagged "confirm in the in-game preview: recorded as already retuned out". If nothing else rolled, write `none`. If you do not know, leave it empty or write `?`: retunes of that piece are flagged "confirm in the in-game preview: R-line history incomplete".

`fixtures/sample_sheet_rev181.xlsx` is a sample snapshot built by `make_fixture.py` (`python tests/make_fixture.py`; the regenerated cells must not change).
