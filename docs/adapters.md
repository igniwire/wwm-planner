# adapters

## Responsibility

Where the inventory comes from. `InventoryRepository` is the interface; `XlsxRepository` reads
the player's build sheet exported as `.xlsx`, and `MemoryRepository` serves an inventory built
in code (tests). The command line (`__main__.py`) wires the sheet, the verifier and the report.

This is the only place in the package that knows the sheet: its tab names, headers and values,
in Spanish or English, are mapped to the domain here and nowhere else. Only
`xlsx_repository.py` imports openpyxl. (`tools/translate_template.py`, outside the package,
builds the English template from the Spanish one.)

## Public API

| Name | Kind | What it does |
|---|---|---|
| `InventoryRepository` | interface | `load() -> Inventory`; raises `DataError` when the source cannot be read. |
| `XlsxRepository(path)` | repository | `load()` reads the summary, guides and inventory tabs of either language; `summary()` returns what the summary tab computes, for the oracle test. |
| `SheetLayout` | value object | The tab names, headers and values of one language: `SPANISH_LAYOUT`, `ENGLISH_LAYOUT` (`LAYOUTS`, in the order they are tried). |
| `MemoryRepository(pieces, profiles)` | repository | Returns the inventory it was built with. |
| `SummaryRow` | value object | `changes`, `extra`, `missing` from one `Resumen` row (`None` when the column is absent). |
| `parse_counts(text, tab_name)` | function | `"1 Min Phys, 2 Power"` → `{'Min Phys': 1, 'Power': 2}`; `tab_name` goes in the error message. |
| `python -m wwm_planner <sheet.xlsx>` | command line | Prints the report; exit 0, `EXIT_BAD_DATA` (1) with an `Error: …` line and no traceback, `EXIT_NOT_READY` (3) when a Python library is missing (`Error: missing Python library: scipy`), or `EXIT_USAGE` (2). stdout and stderr are UTF-8 on every console (the report uses "→", errors name tabs such as `Guías`). |
| `python -m wwm_planner --check` | command line | Runs `self_check.run_self_check()`: prints `Optimizer ready: …` and exits 0, or exits `EXIT_NOT_READY` (3) with an `Error: …` line when a library is missing or the known answer is not found (`SelfCheckFailed`). |

## Sheet mapping

The language is told by the summary tab: `Resumen` is the Spanish sheet, `Summary` the English
one. Spanish / English names:

| Sheet | Domain |
|---|---|
| `Resumen` / `Summary`, column `Perfil` / `Profile`, alone or followed by a note in parentheses (the blank templates say `Perfil (en orden de prioridad)` and `Profile (in priority order)`) | profile names, in priority order (row order), up to the first empty row. Any number of profiles. A guide with counts in `Guías` or checked boxes in `Inventario` under a name that is not a profile stops the reading (`_stop_on_columns_without_profile`): an empty row between profiles would otherwise hide every profile below it |
| `Resumen` / `Summary`, `Cambios hoy` / `Changes today`, `Sobra` / `Extra`, `Falta` / `Missing` | `SummaryRow` (oracle only) |
| `Guías` / `Guides`, one row per line type down to `Total`, one column per profile | `Profile.guide` |
| `Inventario` / `Inventory`, `Pieza` / `Piece`, `Slot`, `Línea 1`…`Línea 5` / `Line 1`…`Line 5` | `Piece.name`, `slot`, `lines` |
| `Inventario` / `Inventory`, `Relay` = `Sí` / `Yes` | `Piece.relayed` |
| `Inventario` / `Inventory`, `Línea R` / `Line R` | `Piece.retuned_line` |
| `Inventario` / `Inventory`, `Excluidas en R` / `Excluded in R` (optional, comma-separated; `?` = unknown) | `Piece.excluded_outcomes`, `retune_history_known` |
| `Inventario` / `Inventory`, one checkbox column per profile, checked when `TRUE`, `Sí`, `Yes`, `x` (`CHECKED_VALUES`) | `Profile.equipped` |
| English slot values (`Disc`, `Fan`, `Mo Blade`…) | unchanged |
| Slot values `Disco`, `Colgante`, `Casco`, `Pechera`, `Abanico`, `Paraguas`, `Tambor`, `Lanza` | `Disc`, `Pendant`, `Helm`, `Chest`, `Fan`, `Umbrella`, `Drum`, `Spear` |
| Slot values `Espada`, `Lanza larga` (duplicates older templates listed) | `Mo Blade`, `Spear` |

## Invariants

- Columns are found by header text, never by position. The summary header row is the first of
  its first 20 rows whose column A is `Perfil` / `Profile`, alone or followed by a note in
  parentheses, so the English title `Profile summary (…)` above it is not taken for it.
- A missing required column, a missing tab, a duplicate piece, a `Línea R` / `Line R` that is
  not a number or a file that is not an `.xlsx` raises `DataError` with a message that says
  what to fix.
- A piece with an R line has a known history only when the `Excluidas en R` column exists and
  does not contain `?`.
- A PvP guide with no cached values (formula columns) is taken from its PvE twin through
  `domain.pvp_guide`, and the profile records it in `guide_derived_from` so the report can ask
  the player to confirm it.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`.

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Hoja sugerida: tabs and columns | `XlsxRepository`, `SheetLayout` | `test_oracle.py`; `xlsx_adapter.feature`: Spanish names, the `Resumen` and `Summary` headers, "A sheet the reader cannot trust…", "An English sheet the reader cannot trust…", "A file that is not the exported sheet…", both blank templates, "The English sheet reads the same as the Spanish one", profile boxes |
| Never hide an option silently (`CLAUDE.md`, ground rule 7): no profile is dropped by an empty row | `_stop_on_columns_without_profile` | `xlsx_adapter.feature`: "An empty row between profiles in the Resumen stops the reading…", "Fewer profiles…" |
| Perfiles PvE y PvP: PvP uses the same guide with Vs. Player instead of DMG vs Boss | `_derive_unsaved_pvp_guides` finds the PvE twin and records it; the rule is `domain.pvp_guide` | `xlsx_adapter.feature`: "A PvP guide with no saved value…", "The reader records which PvP guides it derived…"; `report_content.feature`: "A PvP guide the reader derived is pointed out…" |
| Verificación completa, step 4: unknown R-line history | `_piece` (`Excluidas en R`, `?`) | `xlsx_adapter.feature`: "`Excluidas en R` is optional…" |
| Relay: only `Sí` / `Yes` freezes a piece; Tier 100 origin pieces are not frozen | `_piece` (`SheetLayout.relayed_value`) | `xlsx_adapter.feature`: "Only Sí in the Relay column…", "Only Yes in the Relay column of the English sheet…" |
| Verificación completa, step 1: on a sheet error, `Error: …` and no traceback, on any console | `__main__.py` | `xlsx_adapter.feature`: "The command line prints the report, or one error line…" |
| Oracle: the count matches the sheet's `Resumen` tab (`CLAUDE.md`, Testing strategy) | `summary()` | `test_oracle.py::test_count_matches_the_summary` |

## Known limitations

- The skill (`SKILL.md`) still writes Spanish values (`BUSCAR`, `Pendiente`) into the sheet; using
  the English sheet with the skill needs an approved `SKILL.md` change.
- `Excluidas en R` is not in the player's sheet or the blank template yet.

## What the blank templates show the player

Both templates mark what the player writes (white cells, green tabs), what to fill in first
(yellow: the profile names in `Resumen`, the profile in `Comparación` B1) and what is calculated
(grey cells, grey tabs). Every calculated cell has a data validation that refuses typing ("Celda
calculada" / "Calculated cell"): it works in Excel and Google Sheets, unlike sheet protection,
though a paste can still overwrite it. `Dropdown options` is hidden. `tests/test_template_layout.py`
checks it on both templates; the reader does not depend on colors.
- A piece is frozen only when its `Relay` column is `Sí`; the reader does not look at the Tier
  (`SKILL.md`, "Relay": Tier 100 origin pieces are not frozen).
- The sample fixture was transcribed by hand and still needs to be checked against a real export.
