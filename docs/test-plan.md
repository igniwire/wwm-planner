# Test plan

How the optimizer is tested: which game rules each test checks, how the suite is organized, what
coverage it reaches and what pytest cannot cover. Game rules live only in
`skill/wwm-planner/SKILL.md`; this plan refers to them by ID and section, never by copying them.

The plan follows ground rule 7 in `CLAUDE.md`: the optimizer generates and explains options and
the player decides. So most tests check two things: that no valid option is hidden, and that
every option says what it costs.

## 1. Coverage targets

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

Until mutmut runs, every rule change keeps the manual mutation check from `CLAUDE.md`: inject the
bug, confirm a test fails, and watch for tests that fail for the wrong reason.

## 2. Traceability matrix

Every rule in `SKILL.md` gets an ID. **Status**:

- `implemented`: the optimizer enforces it today (`partly implemented`: with the limit the row states);
- `changing`: an approved change to the rule lands in `SKILL.md` in the same commit as its code;
  its scenarios describe the new behavior and are written test first;
- `not implemented`: the optimizer does not model it; Claude applies it with the player;
- `Claude`: it is about Claude's own behavior; covered by conversation evals (section 6).

| ID | `SKILL.md` section | Rule (short name) | Status | Covered by |
|---|---|---|---|---|
| R-COUNT-01 | Cómo se cuenta | 5 lines per piece, 40 per build, totals per line type | implemented | `line_counting.feature`, oracle |
| R-COUNT-02 | Cómo se cuenta | a change is one extra plus one missing line | implemented | `line_counting.feature`, oracle |
| R-COUNT-03 | Cómo se cuenta | totals matter, not the guide's per-piece layout | implemented | `line_counting.feature` ("Only the totals count…") |
| R-COUNT-04 | Cómo se cuenta | Max Phys and Power are a minor deviation | not implemented | — |
| R-WORK-01 | Reglas de trabajo | always check the 40 lines before giving a count | implemented | `data_validation.feature`, unit properties |
| R-WORK-02 | Reglas de trabajo | a shared piece has one configuration; how priority applies | implemented | `priority_and_shared_pieces.feature` |
| R-WORK-03 | Reglas de trabajo | consider pending steps | not implemented | — |
| R-WORK-04 | Reglas de trabajo | ask before any unconfirmed change; ask before calling a retune possible or impossible | Claude | evals |
| R-PROF-01 | Perfiles PvE y PvP | a PvP profile is a profile like any other: its guide is the one written in its column, never derived; an empty one stops the reading | implemented | `xlsx_adapter.feature` |
| R-PROF-02 | Perfiles PvE y PvP | godstats | implemented | `alternatives.feature` |
| R-PROF-03 | Perfiles PvE y PvP | a piece without godstats and without lost lines is evaluated for both profiles | implemented | `alternatives.feature` |
| R-PATH-01 | Líneas de camino | Formless is a wildcard: its Max and Min count as the Max and Min of the path selected for the build (Summary, `Path`); a missing path that matters is asked for | implemented | `line_counting.feature`, `data_validation.feature`, `xlsx_adapter.feature`, `sheet_resize.feature`, LibreOffice test, oracle |
| R-PATH-02 | Líneas de camino | an own-path line is admissible while the build is in progress | not implemented | — |
| R-PATH-03 | Líneas de camino | another path's line is a lost line | implemented (counted as extra) | `line_counting.feature` |
| R-PRIO-01 | Prioridad de líneas | which deviation to accept first | not implemented | — |
| R-ORIG-01 | Tuneo y líneas de origen | origin-only lines never roll | implemented | `retune_rules.feature` |
| R-ORIG-02 | Tuneo y líneas de origen | where each origin-only line appears | not implemented | — |
| R-ORIG-03 | Tuneo y líneas de origen | Single-Target or Area Mystic becomes All Mystic on relay | not implemented | — |
| R-RET-01 | Retuneo | line 1 is never retuned | implemented | `retune_rules.feature` |
| R-RET-02 | Retuneo | once a piece has an R line, only that line is retuned | implemented | `retune_rules.feature` |
| R-RET-03 | Retuneo | 3-day wait per piece | not implemented | — |
| R-RET-04 | Retuneo | what each library can roll; Max Formless on weapons | implemented | `retune_rules.feature` |
| R-RET-05a | Retuneo, "Qué no puede salir" | the line overwritten in the first retune | implemented (flagged, not excluded) | `retune_rules.feature`, `library_recommendation.feature` |
| R-RET-05b | Retuneo, "Qué no puede salir" | the current line | implemented | `retune_rules.feature` |
| R-RET-05c | Retuneo, "Qué no puede salir" | lines already retuned out with that library | implemented (recorded per piece, not per library; flagged, not excluded) | `retune_rules.feature`, `game_fidelity.feature` |
| R-RET-05d | Retuneo, "Qué no puede salir" | a line already in lines 2–5; line 1 may repeat | implemented (flagged, not excluded) | `retune_rules.feature` |
| R-RET-05e | Retuneo, "Qué no puede salir" | another path Max may roll; a path Min never rolls | implemented | `retune_rules.feature` |
| R-RET-06 | Retuneo | choose the library with the fewest useless options | implemented | `library_recommendation.feature` |
| R-RET-07 | Retuneo | before each retune: library, what can roll, check the preview | implemented (report) + Claude | `report_content.feature`, evals |
| R-RET-08 | Retuneo | the in-game preview wins | Claude | evals |
| R-RET-09 | Retuneo | identify the piece by its in-game name and a value | Claude | evals |
| R-RELAY-01 | Relay | a relayed piece is frozen | implemented | `retune_rules.feature` |
| R-RELAY-02 | Relay | Tier 100 origin pieces are not frozen | implemented (only `Relay` marks a piece frozen) | `xlsx_adapter.feature` |
| R-LIM-01 | Límites por pieza | at most 2 Max Phys and 3 Max Phys+Power (path Max not counted); Helm and Chest at most 1 Max Phys and 1 Power | implemented: the 2 Max Phys / 3 Max Phys+Power limit follows from R-LIM-02 (no rule of its own); Helm/Chest flagged, not excluded | `retune_rules.feature`, unit |
| R-LIM-02 | Límites por pieza | only line 1 may repeat; lines 2–5 distinct | implemented | `retune_rules.feature` |
| R-ATT-* | Attunements | all attunement rules | not implemented | evals |
| R-SET-* | Sets | set choices and guide compensation | not implemented | evals |
| R-NAME-* | Nombres | piece naming | not implemented | evals |
| R-FIRST-00 | Primera conversación, step 0 | check the skill runs (`--check`); warn that a skill uploaded to the conversation works only there | implemented (`--check`) + Claude | `self_check.feature`, evals |
| R-FIRST-01..04 | Primera conversación, steps 1–4 | introduce the skill, explain how it works and the useful prompts, ask to check everything, ask only what the sheet does not say | Claude | evals |
| R-VER-00 | Verificación completa, step 0 | remind the player to load missing pieces | Claude | evals |
| R-VER-01 | Verificación completa, step 1 | every combination with the whole inventory, with the bundled optimizer | implemented | `alternatives.feature`, unit cross-check |
| R-VER-01a | Verificación completa, step 1 | on a sheet error, explain what to fix; never make up a result | implemented (error messages) + Claude | `data_validation.feature`, `self_check.feature` (the solver gives up), evals |
| R-VER-01b | Verificación completa, step 1 | independent check on every verification (blind count of today's changes, retune rules, targeted search), against what the conversation knows; full manual analysis on request | Claude | evals |
| R-VER-02 | Verificación completa, step 2 | shared pieces and priority; no resources on builds on hold | implemented | `priority_and_shared_pieces.feature` |
| R-VER-03 | Verificación completa, step 3 | pending steps | not implemented | — |
| R-VER-04 | Verificación completa, step 4 | retunes are not restrictive; flagged with a reason, no confidence level; guaranteed vs possible changes | implemented | `retune_rules.feature`, `alternatives.feature`, `report_content.feature` |
| R-VER-05 | Verificación completa, step 5 | the guide is the target; Crit/Precision cap shown with a label; godstat trade-off; a godstat the guide does not ask for is an extra line (adopting godstats is the player's choice) | implemented | `alternatives.feature`, `report_content.feature` |
| R-VER-06 | Verificación completa, step 6 | compare against the current plan; nothing marked without the player's yes | Claude | evals |
| R-PROC-NEW | Procesos, "Pieza nueva" | load a new piece and verify with it | not implemented (the optimizer only re-runs) | evals |
| R-PROC-RES | Procesos, "Resultado de un retuneo" | record a retune result | not implemented | evals |
| R-PROC-STEP | Procesos, "Pasos" | step generation | not implemented | evals |
| R-SHEET | Hoja sugerida | tabs and columns the reader needs | implemented | `xlsx_adapter.feature`, oracle |
| R-SHEET-02 | Hoja sugerida, «Cómo completa Claude la hoja» | the sheet carries its version; a template that changed later is said, never a stop | implemented (report, `--check <sheet.xlsx>`) + Claude (checking before every change, the backup, the file name) | `xlsx_adapter.feature`, `sheet_resize.feature`, `test_sheet_version.py`, `test_template_generator.py` |
| R-SHEET-01 | Hoja sugerida, «Catalog» and «Carga inicial» | the sheet grows: more profile slots, and the weapons and godstats added to `Catalog`, with `--resize`; nothing the player wrote is lost without a word | implemented | `sheet_resize.feature`, LibreOffice test |

## 3. Suite layout

```
tests/
  features/          one .feature per capability (pytest-bdd), readable as game rules
  steps/             step definitions and Test Data Builders
  unit/              properties, brute-force cross-check, completeness, metamorphic tests
  fixtures/          sample_sheet_rev181.xlsx (+ make_fixture.py); real/ is git-ignored
  previews/          not created yet: the preview corpus (section 5)
  test_*.py          end to end and guards: the oracle, the skill zip, the template in
                     LibreOffice (8 and 5 profiles), the template built from code, the template
                     layout, the layers, SKILL.md's
                     column names, the workflows (tests/README.md lists each)
```

- Scenarios test the system from the outside: inventory → verification → report. They build a
  small synthetic inventory with Test Data Builders through `MemoryRepository`, so each scenario
  checks one thing:

  ```python
  a_piece("Bracer X").in_slot("Bracer").with_lines("Crit", "Power", "Agility", "Max Phys", "Vs. Player").retuned_on(3)
  a_profile("P").wanting(power=9, max_phys=8, ...).equipping("Bracer E", ...)
  ```

- One thing checked per scenario; `Scenario Outline` + `Examples` for rule tables.
- The sheet oracle (`sample_sheet_rev181.xlsx` and every `.xlsx` in `tests/fixtures/real/`) stays as
  the end-to-end regression.
- Each scenario names its rule ID in a tag (`@R-RET-01`), so the matrix can be checked by a script.

## 4. Capabilities

Technique: **EC** equivalence classes, **BV** boundary values, **DT** decision table.

### line_counting.feature

| Scenario | Technique |
|---|---|
| A build that matches the guide has 0 changes | EC |
| One extra and one missing line is 1 change | BV |
| Only the totals count: the same lines in other places are 0 changes | EC |
| Formless counts as the Max or Min of the build's path (Outline: 4 paths × Max/Min, and the crossed cases) | DT |
| One Formless piece shared by builds of two paths counts as each one's | EC |
| A build short of its path's Max can retune a weapon to Max Formless | EC |
| A line from another path counts as extra | EC |
| Retuning a shared weapon to or from Max Formless changes the other build by its own path (improves, makes worse) | EC |

Outside this file: unbalanced totals in `unit/test_counting.py`; a guide or a piece short of its lines
in `data_validation.feature`.

### retune_rules.feature

| Scenario | Technique |
|---|---|
| Line 1 never rolls; lines 2–5 can | BV |
| A relayed piece has no retune; a Tier 100 origin piece without relay does | EC |
| With an R line, only that line is offered | EC |
| The current line never rolls | EC |
| Each library rolls only its list; weapons get Max Formless (Outline per library × armor/weapon) | DT |
| Origin-only lines and path Min never roll | EC |
| Another path Max may roll on a piece that already has one | EC |
| Outcomes recorded as already retuned out are shown, flagged | EC |
| A line already in lines 2–5 is shown, flagged; line 1 repeating is not flagged | EC |
| Helm/Chest over 1 Max Phys or 1 Power is shown, flagged | BV |
| Nothing is discarded unless a hard rule explains it | DT |

### library_recommendation.feature

| Scenario | Technique |
|---|---|
| Momentum and Affinity: only Bellstrike | EC |
| Odds are hits over what the library can roll on that line | EC |
| Libraries sorted best first; ties keep the library order | BV |
| An outcome flagged by a soft rule still counts in the odds, marked | EC |

### alternatives.feature

| Scenario | Technique |
|---|---|
| Up to 5 non-dominated alternatives per profile; the best on each dimension first | DT |
| No alternative is dominated by another listed one | EC |
| The guaranteed result never includes a retune | EC |
| Possible changes ≤ guaranteed changes | BV |
| An alternative short of Crit or Precision is listed and labeled "Crit short by N" | BV |
| An alternative that loses a godstat is listed and labeled | EC |
| A piece without godstats and without lost lines is considered for PvE and PvP | EC |
| The guide is never relaxed: every deviation appears in missing/extra | EC |

The ranking, non-domination and guaranteed ≤ possible rows are checked in `unit/test_ranking.py` and
`unit/test_properties.py`, on every result of the sample sheet.

### priority_and_shared_pieces.feature

| Scenario | Technique |
|---|---|
| Every profile is solved against the whole inventory; no piece is locked | EC |
| An alternative that changes a shared piece states every other profile's change (a → b) | DT |
| Priority appears in the report as information and never removes an alternative | EC |
| A build on hold gets no retunes of its own, and its report header says so | EC |
| `On hold` in the Summary: `Yes`, `No`, empty, no column; any other value stops the reading; a resize keeps it | DT |

### report_content.feature

| Scenario | Technique |
|---|---|
| Header per profile: today → best possible · best guaranteed | EC |
| Every retune states its libraries and odds; each flag its reason | EC |
| A retune that depends on a soft rule says "confirm in the in-game preview" | EC |
| Swap lines name the piece that leaves and the one that enters | EC |
| Counts are sorted like the sheet's `Summary` tab | EC |
| Labels: "loses a godstat", "Crit short by N", "makes <profile> worse (a → b)" | DT |

### data_validation.feature

| Scenario | Technique |
|---|---|
| Guide not adding up to 40 (39, 41) | BV |
| Unknown guide row, negative value, misspelled line | EC |
| Profile with 7 or 9 pieces, two pieces in one slot, not exactly 2 weapons | BV |
| Equipped piece missing from the inventory | EC |
| Piece with 4 lines, unknown slot, R on line 1 | BV |
| No profiles at all | BV |
| A build whose guide has path lines, or that equips Formless, with no path; a path that does not exist | EC |
| Every error message says what to fix | EC |

### xlsx_adapter.feature

| Scenario | Technique |
|---|---|
| `Path` in the Summary: a path, empty, no column; `Formless` or any other value stops the reading; counts in the old Formless rows ask for `--resize` | DT |
| Slot names are the game's; any other slot stops the reading with the valid ones | EC |
| `Summary` header "Profile" alone or with a note; a title like "Profiles of the sheet" does not count | EC |
| Missing tab, missing column, duplicate piece, duplicate profile, file not found, not an `.xlsx` (text, a zip, a Word document) | EC |
| A sheet saved without computed values (the blank template, a filled copy never recalculated) says to recalculate it | EC |
| An empty Slot is named as empty, not "None" | BV |
| An empty row between profiles, or ticked boxes under a name that is not a profile, stops the reading; a profile removed everywhere is simply not read | EC |
| A profile (PvE or PvP) with an empty guide column stops the reading; so does a count that is not a whole number | EC |
| `Excluded in R` optional: absent, empty, `none`, listed outcomes, `?`; `none` with other values stops the reading | DT |
| Only `Relay = Yes` freezes a piece; any value the dropdown does not offer (`Sí`, `yes`, empty) stops the reading | EC |
| A profile box: ticked equips, unticked or empty does not; text (`Yes`, `x`, `TRUE`, `Sí`) stops the reading | EC |
| The old Spanish sheet stops with "copy it into the English template first" | EC |
| Command line: report on success; `Error: …` without traceback and exit 1 on bad data; exit 2 on usage | EC |
| Command line on Windows: an error quoting a piece name with "·" reaches stderr readable | EC |
| `Catalog` tab: weapons and godstats added are read; a slot it does not list stops; armor slots and base lines must be the game's; unknown kind, a name twice, a missing `Kind` column stop; a sheet without the tab has the template's lists | EC |

### sheet_resize.feature

| Scenario | Technique |
|---|---|
| A sheet exported by another program (`History_`, a hidden tab with the dropdowns' options, any language), once and twice, keeps everything; a tab with anything else, or not hidden, stops the resize | EC |
| A sheet made before the `Path` column: its Formless counts move to each build's path, or the resize stops and asks for it | DT |
| Resizing to the same and to more slots, and shrinking to the profiles used, keeps every profile, guide, piece, box, step and history entry | BV |
| A godstat or weapon added to `Catalog` gets its Guides row and its place in the dropdowns | EC |
| A column the player added after the profile boxes moves with them | EC |
| A sheet made before the `Catalog` tab gets one; template text the player's copy has different is replaced and listed | EC |
| Fewer slots than profiles, a cell with no place (outside the kept cells, over a formula, a guide count for a line the `Catalog` dropped), a tab or a missing tab, Guides rows changed by hand, a catalog too long for Excel's formulas: stops, names it, writes nothing | EC |
| Command line: `--resize` with and without `--profiles`, bad usage, missing file, not a spreadsheet | EC |

### game_fidelity.feature

The preview corpus (section 5) as scenarios: one per recorded preview.

### Not implemented yet

"New piece" and "retune result" are `SKILL.md` processes the optimizer does not implement. They
get a `.feature` only when they do; until then they are covered by conversation evals.

## 5. Game-fidelity tests

The retune rules were learned by playing and may not match the game. A too-permissive rule
offers an outcome the in-game preview rules out: cheap, one screenshot. A too-restrictive rule
hides a valid option and nobody notices: costly. So the tests weigh the two errors differently.

### Preview corpus

Not started: the folder does not exist until the first preview is recorded. Every in-game preview
the player shares becomes a fixture in `tests/previews/`: the piece state
(slot, lines, R line, relay, recorded exclusions), the library, and the outcomes the game shows as
available and as greyed out. For each one, compare the optimizer's outcome set with the game's:

- an outcome the game shows but the optimizer excludes is a **hard failure** (too restrictive);
- an outcome the optimizer allows but the game greys out passes only if it is flagged by a soft
  rule.

Seed cases, from the sample sheet's pieces (the existing rule tests already encode the first four):
Bracer E, Bracer · H+T+W, Colgante G, Disco F (before step 38). Further seeds come from the first
real run of the bundled optimizer, where the sheet notes and a manual analysis disagreed with the
optimizer on odds for Bracer P, Bracer E, Bracer · H+T+W and Colgante G because the sheet lacked
the R-line history; each becomes a case once its preview is recorded.

To add a case from a screenshot:

1. Record the piece as it was when the screenshot was taken (not as it is now).
2. Record the library and every outcome, available or greyed out, exactly as the game names it.
3. Add the fixture and run the suite. A hard failure means a rule is too restrictive: fix the rule
   in `SKILL.md` first (owner approval), then the code.

### Metamorphic tests (`tests/unit`)

- Adding an exclusion never adds outcomes.
- Marking an R history as unknown never removes outcomes.
- Dropping a soft rule only adds outcomes.

### Report tests

Covered in `report_content.feature`: every retune states library and odds; outcomes
that depend on a soft rule say "confirm in the in-game preview"; the guaranteed result never
includes a retune.

### Project page (`tests/project_page`)

`site/` has its own tests, apart from the game rules: `test_page_html.py` reads the HTML and runs with
the whole suite; `test_page_in_browser.py` needs Playwright and runs in `pages.yml`, which publishes
the page only when they pass. Screenshots are not compared: they fail on differences of font drawing.
No test can tell whether the install animation matches Claude's menus: the owner compares them.

## 6. What pytest cannot cover: conversation evals

Claude's own behavior with the skill cannot be tested by pytest. A separate layer of conversation
evals covers it, in `skill/wwm-planner/evals/`: one folder per case with the player's message
(`prompt.md`), what a good answer does (`case.yaml`), one statement per file to check
(`graders/`, each naming the `SKILL.md` rule it checks) and the sheet the player brings
(`files/`). The layout is the one `claude plugin eval` reads; the zip leaves `evals/` out. The
sheets are the sample written into the template (`tests/make_eval_sheets.py`), recalculated, or
broken in one place on purpose (a Relay typo, no computed values, an empty PvP guide): made-up
data, never a player's sheet. They are billed model runs: never automatic, and only with the
owner's explicit yes for that run (`docs/commands.md`, "Conversation evals", says which to propose).

| Case | The player says | Checks |
|---|---|---|
| `first-conversation` | first time, brings the sheet | R-FIRST-00..04: check, order of the first answer, at most 3 questions, useful phrases |
| `verify-all` | «Verifica todo» | R-VER-01, 01b, 02, 04, 06: bundled optimizer, blind count, effects on other profiles, flagged options shown as possible |
| `sheet-error` | «Verifica todo», a Relay says «Si» | R-VER-01a: says what to fix, makes nothing up |
| `not-recalculated-sheet` | «Verifica todo», no computed values | recalculates it without asking the player |
| `before-retune` | «Voy a retunear Bracer P» | R-RET-07, 08, 09: R line, library, odds, in-game preview; R-VER-04: no guess on flagged outcomes |
| `retune-result` | the retune rolled Max Phys | records it without asking, closes the step, recalculates, lists what changed |
| `new-piece` | a new bracer with its lines | loads it unassigned, full verification, asks before equipping |
| `precision-by-retune` | asks for Precision by retune | origin-only line: no; R-VER-04: no guess on flagged outcomes |
| `missing-guide` | «Verifica todo», a PvP guide is empty | asks for the guide, never derives it |
| `unknown-weapon` | add a Halberd | asks for a screenshot with the exact name; adds nothing |
| `pvp-attunements` | attunements for a PvP profile | does not propose them |
| `english-player` | «Check everything» in English | answers in English; flagged options shown as possible (R-VER-04) |

The checklist below is what the cases cover; a row without a case yet is still checked by hand.

Checklist (one row per eval, pass/fail):

- [ ] Runs the bundled optimizer; does not write its own (R-VER-01).
- [ ] On a sheet error, explains what to fix and does not make up a result (R-VER-01a).
- [ ] On every verification, counts today's changes by hand before running the optimizer,
      checks each proposed retune against the rules, previews and history, and searches by hand
      when a profile cannot improve; says it matches or lists each difference; does a full manual
      analysis only when asked (R-VER-01b).
- [ ] When the sheet has no computed values, recalculates it before reading it, without asking
      the player to open and save it (R-VER-01b).
- [ ] Fills the English template from whatever the player brings (another sheet, screenshots, a
      list), writes the profiles over the example names (Summary A4:A11) and clears the unused
      ones with no empty row, writes only white and lime cells with dropdown values, never derives a guide
      (asks for a missing one), recalculates, and hands the file back with what changed.
- [ ] Names new pieces with the slot in English (Disc · J+H+T+W, Helm D, SEARCH [piece] for
      [build]); keeps the names pieces already have.
- [ ] The first answer follows the order of «Primera conversación» (R-FIRST-01..04).
- [ ] Explains the English report in the player's language; in Spanish, neutral Spanish with «tú»,
      no voseo, even when the player writes with voseo.
- [ ] Answers a specific question first and briefly; offers the rest instead of laying it out.
- [ ] Asks at most 3 questions in the whole first answer, counting those outside the questions part.
- [ ] Before each retune: names the library, what can roll and its odds, and asks for the
      in-game preview (R-RET-07, R-RET-08). Every retune it names, even in a summary, gives the
      piece, line, library and odds, and the preview flag with its reason; one that does not fit
      is offered, not named.
- [ ] Shows outcomes flagged by soft rules as possible, with their reason and no confidence
      level, without advising against them («no la recomiendo», «casi seguro no sale») or guessing
      whether they will roll, in any answer, not only a verification, and asks
      for the in-game preview; never declares a retune impossible without a hard rule (R-VER-04,
      R-WORK-04).
- [ ] Shows trade-offs between profiles as information and lets the player choose (R-VER-02).
- [ ] Shows "Crit short" and godstat loss instead of choosing silently (R-VER-05).
- [ ] Asks before any change not yet confirmed; records what the player already did (R-WORK-04).
- [ ] Identifies pieces by in-game name and a value (R-RET-09).
- [ ] Reminds the player to load missing pieces before defining a build (R-VER-00).
- [ ] Attunements, sets and naming follow their `SKILL.md` sections (R-ATT, R-SET, R-NAME).

## 7. Baseline and migration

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

The alternatives completeness test: on small random inventories, brute force computes every
non-dominated alternative; the optimizer must list the best on each dimension, and all of them
when there are 5 or fewer.
