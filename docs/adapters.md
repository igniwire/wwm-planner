# adapters

## Responsibility

Where the inventory comes from. `InventoryRepository` is the interface; `XlsxRepository` reads
the player's build sheet exported as `.xlsx`, and `MemoryRepository` serves an inventory built
in code (tests). The command line (`__main__.py`) wires the sheet, the verifier and the report.

This is the only place that knows the sheet: its Spanish tab names, headers and slot values
are mapped to the English domain here and nowhere else. Only `xlsx_repository.py` imports
openpyxl.

## Public API

| Name | Kind | What it does |
|---|---|---|
| `InventoryRepository` | interface | `load() -> Inventory`; raises `DataError` when the source cannot be read. |
| `XlsxRepository(path)` | repository | `load()` reads `Resumen`, `Guías` and `Inventario`; `summary()` returns what `Resumen` computes, for the oracle test. |
| `MemoryRepository(pieces, profiles)` | repository | Returns the inventory it was built with. |
| `SummaryRow` | value object | `changes`, `extra`, `missing` from one `Resumen` row (`None` when the column is absent). |
| `parse_counts(text)` | function | `"1 Min Phys, 2 Power"` → `{'Min Phys': 1, 'Power': 2}`. |
| `python -m wwm_planner <sheet.xlsx>` | command line | Prints the report; exit 0, `EXIT_BAD_DATA` (1) with an `Error: …` line and no traceback, or `EXIT_USAGE` (2). stdout and stderr are UTF-8 on every console (the report uses "→", errors name tabs such as `Guías`). |

## Sheet mapping

| Sheet | Domain |
|---|---|
| `Resumen`, column `Perfil` (or `Perfil` followed by a note, as in the blank template's `Perfil (en orden de prioridad)`) | profile names, in priority order (row order) |
| `Resumen`, `Cambios hoy` / `Sobra` / `Falta` | `SummaryRow` (oracle only) |
| `Guías`, one row per line type down to `Total`, one column per profile | `Profile.guide` |
| `Inventario`, `Pieza`, `Slot`, `Línea 1`…`Línea 5` | `Piece.name`, `slot`, `lines` |
| `Inventario`, `Relay` = `Sí` | `Piece.relayed` |
| `Inventario`, `Línea R` | `Piece.retuned_line` |
| `Inventario`, `Excluidas en R` (optional, comma-separated; `?` = unknown) | `Piece.excluded_outcomes`, `retune_history_known` |
| `Inventario`, one checkbox column per profile | `Profile.equipped` |
| Slot values `Disco`, `Colgante`, `Casco`, `Pechera`, `Abanico`, `Paraguas`, `Tambor`, `Lanza` | `Disc`, `Pendant`, `Helm`, `Chest`, `Fan`, `Umbrella`, `Drum`, `Spear` |
| Slot values `Espada`, `Lanza larga` (duplicates older templates listed) | `Mo Blade`, `Spear` |

## Invariants

- Columns are found by header text, never by position. The `Resumen` header row is the first of
  its first 20 rows whose column A is `Perfil`, alone or followed by a space and a note.
- A missing required column, a missing tab, a duplicate piece or a file that is not an `.xlsx`
  raises `DataError` with a message that says what to fix.
- A piece with an R line has a known history only when the `Excluidas en R` column exists and
  does not contain `?`.
- A PvP guide with no cached values (formula columns) is derived from its PvE twin, turning
  DMG vs Boss into Vs. Player.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`.

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Hoja sugerida: tabs and columns | `XlsxRepository` | `test_oracle.py`; `xlsx_adapter.feature`: Spanish names, the `Resumen` header, "A sheet the reader cannot trust…", "A file that is not the exported sheet…", the blank template |
| Perfiles PvE y PvP: PvP uses the same guide with Vs. Player instead of DMG vs Boss | `_derive_unsaved_pvp_guides` | `xlsx_adapter.feature`: "A PvP guide with no saved value…" |
| Verificación completa, step 4: unknown R-line history | `_piece` (`Excluidas en R`, `?`) | `xlsx_adapter.feature`: "`Excluidas en R` is optional…" |
| Relay: only `Sí` freezes a piece; Tier 100 origin pieces are not frozen | `_piece` (`RELAYED_VALUE`) | `xlsx_adapter.feature`: "Only Sí in the Relay column…" |
| Verificación completa, step 1: on a sheet error, `Error: …` and no traceback, on any console | `__main__.py` | `xlsx_adapter.feature`: "The command line prints the report, or one error line…" |
| Oracle: the count matches the sheet's `Resumen` tab (`CLAUDE.md`, Testing strategy) | `summary()` | `test_oracle.py::test_count_matches_the_summary` |

## Known limitations

- Only the Spanish sheet is read; the English template (task 5) will need a second header set.
- `Excluidas en R` is not in the player's sheet or the blank template yet.
- A piece is frozen only when its `Relay` column is `Sí`; the reader does not look at the Tier
  (`SKILL.md`, "Relay": Tier 100 origin pieces are not frozen).
- The sample fixture was transcribed by hand and still needs to be checked against a real export.
