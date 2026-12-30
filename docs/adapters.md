# adapters

## Responsibility

Where the inventory comes from. `InventoryRepository` is the interface; `XlsxRepository` reads
the player's build sheet exported as `.xlsx`, and `MemoryRepository` serves an inventory built
in code (tests). The command line (`__main__.py`) wires the sheet, the verifier and the report.

This is the only place in the package that knows the sheet: its tab names, headers and values
(`sheet_schema.py`) are mapped to the domain here and nowhere else. The sheet is the English template
(`template/wwm-planner-sheet.xlsx`), which Claude fills from whatever the player brings. The
template is built from code (`xlsx_template.py`, written by `tools/build_template.py`).

| Module | What it holds |
|---|---|
| `sheet_schema.py` | Names and places: tabs, headers, values, first rows and columns, sizes. |
| `sheet_layout.py` | `SheetLayout`: the profile slots and the catalog of one sheet. |
| `sheet_formulas.py` | Every range and shared formula, from a layout (`References`). |
| `sheet_look.py` | Colors, column widths and `TabWriter`, which gives each cell its look and its guard. |
| `sheet_texts.py` | The longer texts: titles, help tab, guard message. |
| `sheet_version.py` | The version cell and its notice. |
| `xlsx_template.py` | `build_workbook`: one function per tab. |
| `xlsx_repository.py` | The reader. |
| `xlsx_resize.py` | `--resize`. |

## Public API

| Name | Kind | What it does |
|---|---|---|
| `InventoryRepository` | interface | `load() -> Inventory`; raises `DataError` when the source cannot be read. |
| `XlsxRepository(path)` | repository | `load()` reads the summary, guides and inventory tabs; `summary()` returns what the summary tab computes, for the oracle test. |
| `SUMMARY_TAB`, `PIECE_HEADER`, `LINE_HEADERS`, `RELAY_VALUES`… | constants (`sheet_schema.py`) | The template's tab names, headers and values, mapped to the domain only in this module. |
| `MemoryRepository(pieces, profiles)` | repository | Returns the inventory it was built with. |
| `build_workbook(layout)` | builder (`xlsx_template.py`) | The blank sheet for a `SheetLayout`: every tab, formula, look, dropdown and guard. Formulas follow from the layout, so more profiles or catalog lines are the same code with other numbers; a formula over Excel's 8,192 characters raises `ValueError`. |
| `SheetLayout(profiles, weapons, godstats)` | value object (`sheet_layout.py`) | What a sheet holds: its profile slots (example names) and its catalog in sheet order; derives `slots`, `guide_rows`, `lines`. The default is the template: 8 example profiles and `DEFAULT_CATALOG` in the template's order. |
| `sheet_texts.py` | constants | The words the sheet shows: titles, help tab, guard message. |
| `SummaryRow` | value object | `changes`, `extra`, `missing` (`None` when the column is absent) and `on_hold` from one `Summary` row. |
| `parse_counts(text, tab_name)` | function | `"1 Min Phys, 2 Power"` → `{'Min Phys': 1, 'Power': 2}`; `tab_name` goes in the error message. |
| `python -m wwm_planner <sheet.xlsx>` | command line | Prints the report; exit 0, `EXIT_BAD_DATA` (1) with an `Error: …` line and no traceback, `EXIT_NOT_READY` (3) when a Python library is missing (`Error: missing Python library: scipy`) or the solver stops without an answer (`SolverError`), or `EXIT_USAGE` (2). stdout and stderr are UTF-8 on every console (the report uses "→", errors quote piece names the player wrote). |
| `python -m wwm_planner --resize <sheet.xlsx> <new.xlsx> [--profiles N]` | command line | `resize_sheet` (`xlsx_resize.py`): prints what it wrote and that the new sheet needs a recalculation, exit 0; `Error: …` and `EXIT_BAD_DATA` when it would lose a cell; `EXIT_USAGE` on bad arguments. |
| `resize_sheet(source, destination, profile_slots)` | function (`xlsx_resize.py`) | Rebuilds the sheet with `build_workbook` (the slots asked for, default as many as it has, and its `Catalog`'s weapons and godstats) and copies every cell the player wrote: Summary names, On hold and Path, Comparison B1, Inventory rows (profile boxes by slot, columns after them shifted), Guides counts by line name, notes below the Guides and to their right, Steps and History rows. Template text the copy has different is replaced and listed (`ResizeResult.replaced_texts`); a cell with no place (a profile beyond the slots, a guide count for a line the `Catalog` dropped, a value over a formula or outside those areas), an unknown or missing tab, or Guides rows changed by hand stops it before anything is written. A sheet without `Catalog` (made before it) gets one with the template's lists, and keeps any Guides row the player added by hand. |
| `python -m wwm_planner --check` | command line | Runs `self_check.run_self_check()`: prints `Optimizer ready: …` and exits 0, or exits `EXIT_NOT_READY` (3) with an `Error: …` line when a library is missing or the known answer is not found (`SelfCheckFailed`, `SolverError`). |
| `python -m wwm_planner --check <sheet.xlsx>` | command line | `XlsxRepository.version_status()`: prints the skill version and, on the second line, `Sheet version …: up to date` or `Update the sheet. …`; exits 0 either way. Reads only Summary A2, so the sheet may be not recalculated |

## Sheet mapping

| Sheet | Domain |
|---|---|
| `Summary`, column `Profile`, alone or followed by a note in parentheses (the blank template says `Profile (in priority order)`) | profile names, in priority order (row order), up to the first empty row. Any number of profiles. A guide with counts in `Guides` or checked boxes in `Inventory` under a name that is not a profile stops the reading (`_stop_on_columns_without_profile`): an empty row between profiles would otherwise hide every profile below it |
| `Summary`, `Changes today`, `Extra`, `Missing` | `SummaryRow` (oracle only) |
| `Summary`, `A2`: `Sheet version: <version>`, written by the template and by `--resize` (`sheet_version.py`) | `version_notice()`: the line the report starts with when the template changed after the sheet was made (`TEMPLATE_CHANGED_IN`), or when the sheet has no version. A notice, never a stop |
| `Summary`, `On hold` (optional): `Yes` puts the build on hold; `No`, empty or no column means active; any other value stops the reading (`ON_HOLD_VALUES`) | `Profile.on_hold` |
| `Summary`, `Path` (optional column): `Bellstrike`, `Silkbind`, `Bamboocut` or `Stonesplit`; empty or no column means not said, which stops the reading only when the build's guide has path lines or it equips Formless (`_stop_on_missing_paths`); any other value, `Formless` included, stops the reading (`read_path`) | `Profile.path` |
| `Guides`, one row per line type down to `Total`, one column per profile. Formless has no row; counts in the rows older sheets had for it (`OLD_FORMLESS_ROWS`) stop the reading and ask for `--resize` | `Profile.guide` |
| `Catalog` (optional), `Slot`·`Kind` and `Line`·`Kind` (each `Kind` right after its name column), down to the first empty name | `Inventory.catalog`: `Weapon` slots and `Godstat` lines. The `Armor` slots and `Base` lines must be exactly the game's (`ARMOR_SLOTS`, `BASE_LINES`); another kind, a name listed twice or a missing `Kind` column stops the reading (`_catalog_kinds`, `_stop_unless_exactly`). A sheet without the tab (made before it) has the template's lists, `DEFAULT_CATALOG` |
| `Inventory`, `Piece`, `Slot`, `Line 1`…`Line 5` | `Piece.name`, `slot` (the catalog's slot names, checked while reading: any other stops it), `lines` |
| `Inventory`, `Relay`: `Yes` (relayed), `No` or `Origin`; any other value, empty included, stops the reading (`RELAY_VALUES`), so a relayed piece is never read as free to retune | `Piece.relayed` |
| `Inventory`, `Line R` | `Piece.retuned_line` |
| `Inventory`, `Excluded in R` (optional, comma-separated; `none` = nothing else rolled; empty or `?` = unknown) | `Piece.excluded_outcomes`, `retune_history_known` |
| `Inventory`, one checkbox column per profile: ticked (`TRUE`) equips the piece; unticked or empty does not; any other value (`Yes`, `x`, text `TRUE`, `Sí`) stops the reading, because the sheet's formulas count only ticked boxes and would disagree with the optimizer (`_box_is_ticked`) | `Profile.equipped` |

The profile names in the `Guides` and `Inventory` headers are formulas (`='Summary'!A4`): the
reader needs the values a spreadsheet computed, so a sheet Claude filled is recalculated before it
is read. A sheet with no profile name in the `Guides` header (saved by openpyxl and never
recalculated, like the blank template) stops with a message that says to recalculate it, not
that a guide is missing.

## Invariants

- Columns are found by header text, never by position. The summary header row is the first of
  its first 20 rows whose column A is `Profile`, alone or followed by a note in parentheses, so
  the title `Profile summary (…)` above it is not taken for it.
- A missing required column, a missing tab, a duplicate piece or profile, an unknown or empty slot, a `Relay` the
  dropdown does not offer, a profile box that is not a checkbox (text, even `TRUE`, is named as
text), a `Line R` that is not a number
  or a file that is not an `.xlsx` (a zip or a Word document renamed to it too) raises `DataError` with a message that says what to fix. The
  old Spanish sheet (a `Resumen` tab and no `Summary`) says it must be copied into the English
  template first.
- A piece with an R line has a known history only when its `Excluded in R` cell lists lines without
  `?`, or says `none`. No column, an empty cell or `?` mean unknown: a cell nobody filled is never
  read as "nothing else rolled". `none` together with other values stops the reading.
- Every profile, PvE or PvP, needs a guide column with numbers; an empty one stops the reading, and
  so does a count that is not a whole number (`_whole_counts`): it is never cut to one.
  No guide is taken from another profile.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`.

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Hoja sugerida: tabs and columns | `XlsxRepository` and its tab and header constants | `test_oracle.py`; `xlsx_adapter.feature`: slot names, the `Summary` header, "A sheet the reader cannot trust…", "A slot the game does not have…", "A file that is not the exported sheet…", the blank template, profile boxes |
| Never hide an option silently (`CLAUDE.md`, ground rule 7): no profile is dropped by an empty row, no box is misread | `_stop_on_columns_without_profile`, `_box_is_ticked` | `xlsx_adapter.feature`: "An empty row between profiles in the Summary stops the reading…", "Ticked boxes under a profile the Summary does not have…", "Fewer profiles…", "A profile box is a checkbox…", "Text in a profile box stops the reading…" |
| Perfiles PvE y PvP: a PvP profile is a profile like any other; its guide is the player's | `_guides` (an empty column stops the reading) | `xlsx_adapter.feature`: "A PvP profile's guide is the one written in its column…", "A profile with no guide stops the reading…" |
| Verificación completa, step 4: unknown R-line history | `_piece` (`Excluded in R`, `none`, `?`) | `xlsx_adapter.feature`: "`Excluded in R` is optional…", "`none` together with other values…" |
| Relay: only `Yes` freezes a piece; Tier 100 origin pieces are not frozen | `_relay`, `_piece` (`RELAYED_VALUE`, `RELAY_VALUES`) | `xlsx_adapter.feature`: "Only Yes in the Relay column…", "A Relay the dropdown does not offer…" |
| Verificación completa, step 1: on a sheet error, `Error: …` and no traceback, on any console | `__main__.py` | `xlsx_adapter.feature`: "The command line prints the report, or one error line…" |
| Oracle: the count matches the sheet's `Summary` tab (`CLAUDE.md`, Testing strategy) | `summary()` | `test_oracle.py::test_count_matches_the_summary` |

## Known limitations

- `Excluded in R` is not in the player's sheet or the blank template yet.
- A piece is frozen only when its `Relay` column is `Yes`; the reader does not look at the Tier
  (`SKILL.md`, "Relay": Tier 100 origin pieces are not frozen).
- The sample fixture was transcribed by hand and still needs to be checked against a real export.
- The template holds 8 profiles and the Guides rows A2:A32; the dropdowns read fixed ranges of
  the `Catalog` tab. A weapon or godstat the player adds to `Catalog` is read by the optimizer
  at once, but the dropdowns and the Guides rows include it only after `--resize`.
- `--resize` keeps values, not looks: a color or width the player set by hand goes back to the
  template's. It never drops content: a formula the player wrote, or a value over one of the
  template's formulas, stops the resize and is named (in `Catalog`, which is rebuilt, a formula is
  skipped).
- Quirks kept from the hand-made template (the builder reproduces it cell by cell): the Builds
  tab reads Steps rows 2–209 while Steps formats rows 2–129.

## Formless and the Path column

Summary and Comparison count with one formula (`References.lines_counted`): the row's own line, plus
Formless when the row is the Max or Min of the profile's `Path`. `Check` asks for the Path in the
same cases the optimizer stops (`References.path_is_needed`, `domain/validation.py`).

A sheet made before 0.1.6 counted Formless in two Guides rows that are gone. `--resize` moves those
counts to the Max or Min of each build's path (adding them to the row's own count, if any). The path
has to be in the old sheet first: `Path` in Summary I3 and each value below it. Without it, a build
with counts there stops the resize, which names the builds and those cells: the path is never guessed.

## Sheets that come back from another program

A player's sheet came back from an export with two changes the template never makes (2026-12-30; no
file properties, probably Google Sheets): `History` was `History_` (Excel reserves the first name)
and the dropdowns read a hidden tab, `Opciones de lista desplegable`. The reader needs neither tab.
`--resize` undoes both (`_undo_export_changes`): it renames the tab, and leaves out a hidden tab when
every value in it is an option of the dropdowns (its name depends on the player's language), saying
so. Any other tab still stops the resize. `tests/exported_sheet.py` makes these changes for the tests.

## What the blank template shows the player

The template marks what the player writes (white cells, gunmetal tabs), what to fill in first
(lime: the profile names in `Summary`, the profile in `Comparison` B1) and what is calculated
(light grey cells, grey tabs). Every calculated cell has a data validation that refuses typing
("Calculated cell"): it works in Excel and Google Sheets, unlike sheet protection, though a paste
can still overwrite it. The `Catalog` tab (green) lists what the dropdowns offer: the game's own
values (armor slots, base lines, Relay, Status) are light grey and refuse typing; the player adds
weapons and godstats below them, with a `Kind` dropdown. `tests/test_template_generator.py` checks the
committed template is exactly what `build_workbook()` builds; `tests/test_template_layout.py` checks it;
the reader does not depend on colors.

Claude fills the template with openpyxl and recalculates it with LibreOffice in claude.ai
(24.2 there), so the formulas use no function newer than Excel 2010 (TEXTJOIN gave #NAME? in an
older Excel; Extra and Missing join their terms with `&` instead), only functions LibreOffice 24.2
computes and no Excel 365 dynamic arrays (openpyxl drops them). In claude.ai the xlsx skill's
`recalc.py` recalculates a copy and writes only the computed values into the filled file, so the
guard and the colors stay as openpyxl left them. LibreOffice's own save, which the tests use,
rewrites the whole file (the guard keeps working but its formula becomes `0`): its output is for
checking values, not for a player. `tests/test_template_layout.py` checks the guard and colors on
the blank template and on a copy filled the way Claude fills it (`tests/template_filling.py`).
`tests/test_sheet_in_libreoffice.py` fills the template, recalculates it, reads it back with the
optimizer and compares the sheet's counts with the optimizer's: the sample, the sample with a
Sword + Spear build in its last slot (read and verified end to end), and the sample resized to 12
profile slots.

The template has 8 profile slots (Summary A4:A11) with example names the player writes over,
in priority order and with no empty row between them. A slot whose name is cleared shows blank
cells everywhere (Summary, Builds, Guides and Inventory headers; no 0, no #N/A), so a player
with fewer profiles gets a sheet without errors; `test_sheet_in_libreoffice.py` checks it with 5
profiles. An example name left in place is read as a profile and, with no guide, stops the
reading ("Could not find the guide for …").
