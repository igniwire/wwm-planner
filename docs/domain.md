# domain

## Responsibility

The game's vocabulary as immutable value objects (pieces, profiles, variants, the inventory),
the catalog of weapons and godstats, the base lines and the armor slots, counting a set of lines against a guide, and the input checks
that turn bad data into a clear `DataError`.

It does not know what a retune can roll (`retuning`), how pieces are chosen (`solving`) or where
the data comes from (`adapters`). It imports nothing outside the standard library.

## Public API

| Name | Kind | What it does |
|---|---|---|
| `Piece` | value object | Name, slot, 5 lines, `relayed`, `retuned_line` (the R line), `excluded_outcomes`, `retune_history_known`. Validates line count and R line on creation; its slot is checked against the catalog (`Catalog.check_slot`) by the reader and the validation. |
| `Profile` | value object | Name, `guide` (guide row → count), `equipped` piece names, `on_hold`. A PvP profile is a profile like any other. |
| `Variant` | value object | A piece as it is or after one retune: `lines`, `line_number`, `old_line`, `new_line`, `flags` (soft-rule `RetuneFlag`s), `odds` (`LibraryOdds`, best first); `is_retune`. |
| `LibraryOdds` | value object | One library's odds of rolling a wanted line: `library`, `hits`, `fewest_options`, `most_options` (computed by `retuning`). |
| `RetuneFlag` | value object | A soft rule's warning that an outcome may not roll: `reason`, `names_the_outcome`. No confidence level: the in-game preview shows for certain what cannot roll (owner, 2026-12-09). |
| `Inventory` | value object | `pieces` (name → `Piece`), `profiles` (highest priority first) and `catalog` (`DEFAULT_CATALOG` unless given). |
| `Catalog` | value object | The growing lists: `weapons` (slots) and `godstats` (lines; every weapon % is one). Refuses an armor slot listed as a weapon and a base line or row listed as a godstat. Derives `slots`, `known_lines`, `guide_keys`; `check_slot(piece_name, slot)` raises `DataError` with the valid slots. |
| `DEFAULT_WEAPONS`, `DEFAULT_GODSTATS`, `DEFAULT_CATALOG` | constants | The template's weapons (Fan, Umbrella, Mo Blade, Spear, Drum, Sword, Dual Blades, Rope Dart, Heng Blade, Dual Spears, Gauntlets) and godstats (today's plus `Art of Sword DMG Boost`, the only weapon % name confirmed beyond the first ones), in the order of its dropdowns; `DEFAULT_CATALOG` is the catalog of a sheet without a `Catalog` tab and of inventories built in code. |
| `diff(lines, guide, path)` | function | Guide row → lines over (positive) or under (negative) the guide; equal rows omitted. `path` is the build's: its Formless lines count as that path's. |
| `changes(lines, guide, path)` | function | Change count: the larger of total extra and total missing. |
| `lines_of(variants)` | function | All lines of a selection of variants. |
| `equipped_lines(names, pieces)` | function | All lines of the named pieces, as they are. |
| `count_key(line, path)` | function | The guide row a line counts towards in a build of that path: Max Formless → `Max <path>`, Min Formless → `Min <path>`, any other line → itself. |
| `validate_inventory_and_profiles(pieces, profiles, catalog)` | function | Raises `DataError` on the first problem found; slots first (as `Piece` did on creation before the catalog), then profiles, guides and lines. |
| `is_weapon(slot)` | function | Every slot that is not one of the 6 armor slots (meaningful for a known slot). |
| `is_godstat(row)` | function | Every line or guide row that is not a base one (meaningful after validation). |
| `any_of(options)` | function | "Yes, No or Origin": the accepted values, as the messages list them. |
| `DataError` | exception | Bad input: a piece, guide or profile entered wrong; the message says what to fix. |
| `SolverError` | exception | The solver stopped without an answer; the data may be right. |
| `LINES_PER_PIECE`, `FIRST_LINE`, `RETUNABLE_LINE_NUMBERS`, `LINES_PER_BUILD` | constants | 5, 1, (2–5), 40. |
| `PATHS`, `PATH_MAX`, `PATH_MIN`, `COMMON_LINES`, `BASE_LINES`, `BASE_GUIDE_ROWS`, `PATH_GUIDE_ROWS`, `FORMLESS_LINES`, `ORIGIN_ONLY_BASE_LINES`, `CAPPED` | constants | Base lines, the ones every catalog has (PATHS are the four a build can select, Formless is not one; PATH_MAX and PATH_MIN derive from PATHS plus the Formless lines; the guide rows are the base lines without Formless; BASE_LINES is common plus path lines; ORIGIN_ONLY_BASE_LINES is Precision). |
| `ARMOR_SLOTS`, `PIECES_PER_BUILD`, `WEAPONS_PER_BUILD` | constants | The 6 armor slots; a build is 8 pieces, 2 of them weapons. |

## Invariants

- Every value object is frozen; mappings are read-only (`MappingProxyType`) and sequences are tuples.
- A `Piece` always has exactly 5 lines and an R line of 2–5 or none.
- A catalog never lists an armor slot as a weapon nor a base line as a godstat, so `is_weapon` and
  `is_godstat` agree with it on every known name.
- `changes` is 0 exactly when `diff` is empty.
- After `validate_inventory_and_profiles`: every piece has a slot the catalog knows; every guide uses known rows, has no negative values
  and adds up to 40; every profile equips 8 existing pieces in 8 distinct slots, 2 of them
  weapons; every piece line and every outcome recorded as retuned out is known.
- A profile's `path` is one of `PATHS` or `None`; it is never `None` when its guide asks for path
  lines or it equips Formless lines.
- Line positions do not matter for counting; only totals per guide row do.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`.

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Cómo se cuenta: 5 lines per piece, 40 per build, totals per line type | `LINES_PER_PIECE`, `LINES_PER_BUILD`, `diff` | `test_oracle.py::test_count_matches_the_summary`, `line_counting.feature`: "Only the totals count…"; `data_validation.feature`: "A guide must add up to 40 lines", "A piece has 5 lines…" |
| Cómo se cuenta: a change is one extra plus one missing line | `changes` | `test_oracle.py::test_count_matches_the_summary` |
| Líneas de camino: Formless is a path wildcard: its Max and Min count as the Max and Min of the build's path, which the player selects (the main weapon's when the two differ) | `Profile.path`, `count_key`; `_validate_path` stops a build whose path matters and is not said | `line_counting.feature`: "A Formless line counts as…", "The same Formless piece counts as a different path…", "A Silkbind build that lacks a Max Silkbind…"; `data_validation.feature`: "A build whose path matters…"; `test_oracle.py` |
| Tuneo y líneas de origen: origin-only lines | Godstats plus `ORIGIN_ONLY_BASE_LINES`: no library lists them (`retuning`), so retuning needs no catalog | `retune_rules.feature`: "Origin-only lines and path Min never roll" |
| Perfiles PvE y PvP: godstats; adopting them is the player's choice (only those the guide asks for can be lost, any other is an extra line) | `Catalog.godstats`, `is_godstat` (used by `solving`: the godstat-lines-lost dimension, and `reporting`) | `alternatives.feature`: "An option short of a capped line or a godstat…", "Only capped lines and godstats are labeled…", "Adopting godstats is the player's choice…"; `data_validation.feature`: "A weapon and a godstat the catalog lists load like any other" |
| Retuneo: Max Formless on weapons; a build has 2 weapons | `is_weapon` (used by `retuning.libraries` and the validation) | `retune_rules.feature`: "Each library rolls only its list…" (a Sword row); `data_validation.feature`: "A profile equips 8 pieces…" |
| Input checks on the catalog | `Catalog.__post_init__`, `Catalog.check_slot` | `data_validation.feature`: "A weapon or a godstat the catalog does not list…", "A catalog cannot list an armor slot as a weapon…" |
| Verificación completa, step 5: Crit and Precision have a cap | `CAPPED` (used by `solving`: the Crit/Precision-short dimension) | `test_properties.py::test_crit_and_precision_short_is_what_the_alternative_lacks`, `test_edge_cases.py::test_unreachable_crit_is_listed_short_not_refused` |
| Input checks (bad data never gives a made-up answer) | `validation.py`, `Piece.__post_init__` | `data_validation.feature` |

## Known limitations

- In the game Formless follows the martial art in use and changes on weapon switch. A build whose
  weapons are of two paths is counted with one, `Profile.path`; the other weapon's is not modeled
  (`SKILL.md`, "Líneas de camino": Claude tells the player).
- Set bonuses that add or remove Crit or Precision are not modeled: the player adjusts the
  guide in the sheet (`SKILL.md`, "Sets").
- The sheet's `Catalog` tab gives the catalog (`adapters.md`); a sheet without it, and every
  inventory built in code, uses `DEFAULT_CATALOG`.
