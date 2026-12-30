# Architecture

Read this first, then the doc of the package you are going to touch, then the code. Game rules
live only in `skill/wwm-planner/SKILL.md`; these docs point to its sections and never copy them.

## Layers

| Package | Responsibility | Doc |
|---|---|---|
| `domain/` | Game concepts as immutable value objects, the catalog of weapons and godstats, counting against a guide, input checks. | [domain.md](domain.md) |
| `retuning/` | What a retune can roll on one piece: hard rules (never offered) and soft rules (offered, flagged), library odds. | [retuning.md](retuning.md) |
| `solving/` | Picks the best 8 pieces for one profile (MILP in production, brute force as test oracle). | [solving.md](solving.md) |
| `verification.py` | Solves every profile with the whole shared inventory; reports retune effects and shared-piece conflicts. | [verification.md](verification.md) |
| `reporting.py` | Turns results into the report text Claude explains to the player. | [reporting.md](reporting.md) |
| `adapters/`, `__main__.py` | Where the inventory comes from (the exported sheet, or memory for tests) and the command line. | [adapters.md](adapters.md) |
| `self_check.py` | Solves a small inventory whose answer is known (`--check`): proves the optimizer runs where Claude runs it. | [adapters.md](adapters.md) |

## Flow

```
sheet.xlsx ──► XlsxRepository.load() ──► Inventory (pieces + profiles in priority order)
                                              │
                                              ▼
                                  BuildVerifier.verify()
                                   │  for each profile:
                                   │    SelectionRequest ──► Solver.alternatives()
                                   │                           └─ candidate_variants()
                                   │                                └─ retuning.piece_variants()
                                   │    rank_alternatives() ──► up to 5 shown
                                   ▼
                  Verification (profiles, conflicts) ──► ReportPresenter.render() ──► report text
```

`python -m wwm_planner <sheet.xlsx>` (`__main__.py`) wires these steps together;
`--resize` rebuilds a sheet (`adapters/xlsx_resize.py`) and touches none of them. It and
`self_check.py` are the only places that pick the production solver (`BuildVerifier(MilpSolver())`).

## Dependency rules

Each package may import only from the packages above it in this list:

1. `domain` imports nothing else from the project, and never scipy, numpy, openpyxl or pytest.
2. `retuning` imports `domain`.
3. `solving` imports `domain` and `retuning`; only `milp_solver.py` imports numpy and scipy.
4. `verification` imports `domain` and `solving`.
5. `reporting` imports `domain`, `solving` (the result types) and `verification`; it only formats:
   the odds it shows come computed in each retune (`Variant.odds`).
6. `adapters` imports `domain`; it is the only package that imports openpyxl.
7. `self_check` imports `domain`, `solving` and `verification`, and numpy, scipy and openpyxl only
   to report their versions; it imports them inside `run_self_check`, so a missing library is a
   `ModuleNotFoundError` that `__main__` reports.
8. `__main__` imports everything it wires, inside the functions that use it, for the same reason.

Sheet names (tabs, headers, slot values) and places appear only in `adapters/sheet_schema.py`
(`SUMMARY_TAB`, `PIECE_HEADER`…), which the reader, the template builder and `--resize` share
([adapters.md](adapters.md) lists what each module holds); the longer texts are in
`adapters/sheet_texts.py`, the version cell in `adapters/sheet_version.py`, and the names only older
or exported sheets have in `adapters/xlsx_resize.py`. The blank template,
`template/wwm-planner-sheet.xlsx` (written by `tools/build_template.py`), is in English; Claude fills it with openpyxl and recalculates it
with LibreOffice in claude.ai, so its formulas use no function newer than Excel 2010 (none with the
`_xlfn.` prefix: they give #NAME? in an older Excel), only functions LibreOffice 24.2 computes and
no Excel 365 dynamic arrays (`tests/test_sheet_in_libreoffice.py`).

## Where to add things

| To add… | Touch | Also |
|---|---|---|
| A retune library | a `Library` subclass in `retuning/libraries.py`, added to `LIBRARIES` | `SKILL.md` first (owner approval), tests, `retuning.md` |
| A retune rule | a `HardRetuneRule` (the game never rolls it) or a `SoftRetuneRule` (it may not roll: flagged) in `retuning/rules.py`, added to `HARD_RETUNE_RULES` or `SOFT_RETUNE_RULES` | same; then inject the bug and confirm a test fails. A new hard rule needs the owner's approval |
| A base line (common or path) | the sets in `domain/lines.py` | the sheet's `Guides` rows; `SKILL.md` first (owner approval) |
| A weapon or a godstat | nothing in code: a row in the player's `Catalog` tab | the template's default list: `DEFAULT_WEAPONS` / `DEFAULT_GODSTATS` in `domain/catalog.py` |
| A dimension of the score | a field of `AlternativeScore` and `DIMENSIONS` in `solving/alternatives.py`, its vector in `milp_solver.py` | owner approval first; `reporting.DIMENSION_NAMES`; the completeness cross-check |
| A tie-break preference | a named cost constant in `solving/alternatives.py` | derive it from `PIECES_PER_BUILD` like the others, so each weight stays above the most the next ones can add up over a build; the MILP weights (`_Model.score_sum_weight`, `primary_weight`) follow on their own |
| A new data source | an `InventoryRepository` in `adapters/` | `adapters.md` |
| A report line | `reporting.py` | `reporting.md` |

## Packaging the skill

`python tools/build_skill.py` writes `dist/wwm-planner.zip` (git-ignored): `SKILL.md`, `LICENSE`,
the blank template (`assets/wwm-planner-sheet.xlsx`) and a copy of `src/wwm_planner/` under `scripts/`, so the skill runs the optimizer with
`python -m wwm_planner <sheet.xlsx>` from `scripts/`. The zip is reproducible (sorted entries,
fixed timestamps). `tests/test_build_skill.py` builds it, extracts it and runs the bundled copy.
A pushed `v*` tag attaches it to a GitHub release (`.github/workflows/release.yml`).

Every command (tests, coverage, mutation, tools, CI, releases) is in [commands.md](commands.md).

## Project page

`site/` is the public page, <https://igniwire.github.io/wwm-planner/>: static HTML and CSS with no
build step, `index.html` in English and `es/index.html` in Spanish, sharing `site/assets/` (the
styles `wwm-page.css`, icons, the share images `og-en.png` / `og-es.png`, and the fonts as `woff2` with their OFL licenses, so
the page loads nothing from other sites). All the content is written in the HTML, so it reads
without JavaScript; a text that changes is changed in both pages. The script files are in
`site/assets/` (both languages, no dependencies):

- `wwm-install.js` (`<wwm-install>`, the install steps) and `wwm-inventory.js` (`<wwm-inventory>`,
  loading the inventory from a video): two animations that stop off screen, have a pause button and
  wait for Play under `prefers-reduced-motion`. Each element holds its steps as a plain list, shown
  only when the animation does not load: a step that changes is changed in the script and in both pages.
- `wwm-scenes.js`: the three illustrations (inline SVG, animated in `wwm-page.css`), the sample chat,
  the requests to the Bookkeeper, and the copy and share buttons. An illustration plays once, and again when clicked or with its
  replay button; without JavaScript or under `prefers-reduced-motion` it stays in its final state.
  Each request is a list item of the HTML (situation, request, what to attach): the script makes the
  situation a button that writes the request in the box to copy, and without it the list is read as it
  is. Calling the skill (`/wwm-planner`) is the first situation and in no other request: it is done once
  per conversation.

Two short inline scripts choose the language: the main address opens `es/` when the browser's first
language is Spanish, and the language picked with EN/ES (kept in `localStorage`) wins. `es/` never
redirects, so a link to it opens in Spanish for everyone. Both keep the section named in the address:
a new section needs its two names in the list at the top of `index.html` and in `data-other` in each
page. `#what-it-does`, `#how-it-works`, `#que-hace` and `#como-se-usa` come from links already shared:
keep them. Its design, colors and texts come from the designer: a
change to them is the owner's call. Both download buttons point to
`releases/latest/download/wwm-planner.zip`, so every release must attach a file with exactly that
name (`release.yml` does). The Support section shows the free ways to help; the donation request, its
illustration and its sentence in the questions are `hidden` until there is a donation platform. The content between the header and the footer is in `<main>` (Lighthouse accessibility needs the landmark). `.github/workflows/pages.yml` publishes only `site/`, on a push to `main` that changes it and after its tests (`tests/project_page/`) pass.

## Keeping the docs in sync

A code change updates its package doc in the same commit. A rule change starts in `SKILL.md`
(with the owner's approval); the docs only update their "Game rules implemented" table.
