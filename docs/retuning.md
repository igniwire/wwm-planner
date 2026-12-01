# retuning

## Responsibility

Answers three questions about a single piece: which lines a retune can roll on each of its
lines, which library gives the best odds for a wanted line, and which piece it can become with
one retune (its *variants*). It also checks whether a piece's 5 lines are valid for its slot.

It does not choose pieces, count changes against a guide or decide anything for the player:
the solver uses the variants, and the report shows the odds. It knows nothing about the sheet,
scipy or pytest.

Modules: `libraries.py` (Strategy: one class per library), `rules.py` (Specification: one
class per rule), `outcomes.py` (functions that combine both).

## Public API

| Name | Kind | What it does |
|---|---|---|
| `Library` | abstract class | A retune library; `options(slot)` returns what it can roll on that slot. |
| `Bellstrike`, `Silkbind`, `Bamboocut`, `Stonesplit` | `Library` | The four libraries. The last three share `PathLibrary` (Max Formless on weapons). |
| `LIBRARIES`, `LIBRARY_NAMES` | constants | All libraries, in tie-break order. |
| `RetuneCandidate` | value object | One possible retune: `piece`, `line_number`, `outcome`; derives `current_line` and `resulting_lines`. |
| `RETUNE_RULES` | constant | The `RetuneRule`s every retune must satisfy. |
| `PIECE_LINES_RULES` | constant | The `PieceLinesRule`s every piece (and every retune result) must satisfy. |
| `retune_is_allowed(candidate)` | function | Every retune rule holds and the resulting lines are valid. |
| `retune_outcomes(piece, line_number)` | function | `{outcome: (library names…)}` for that line. |
| `library_odds(piece, line_number, wanted)` | function | `[(library, hits, options)]` for libraries that can roll something wanted, best odds first. |
| `piece_lines_are_valid(lines, slot)` | function | Every piece rule holds. |
| `piece_variants(piece)` | function | The piece as it is plus every one-retune variant, each with its libraries and `confirm_in_preview`. |

## Invariants

- The first variant of `piece_variants` is always the piece as it is (`is_retune` false).
- A relayed piece has exactly one variant.
- No variant retunes line 1; with an R line, every retune variant is on that line.
- An outcome is listed only for the libraries whose `options(slot)` include it.
- `library_odds` never returns a library with zero hits; ties keep the `LIBRARIES` order.
- `confirm_in_preview` is true on every retune variant of a piece whose R-line history is unknown.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`, "Reglas del juego".

| SKILL.md section | Where in the code | Tests (`tests/test_rules.py`) |
|---|---|---|
| Retuneo: line 1 is never retuned | `LineOneIsNeverRetuned` | `test_line_1_is_never_retuned`, `test_r_on_line_1_is_an_error` |
| Retuneo: only the R line can be retuned again | `OnlyTheRetunedLineAgain` | `test_with_an_r_line_only_that_line_is_retuned` |
| Relay: a relayed piece is frozen | `RelayedPieceIsNeverRetuned` | `test_relayed_piece_is_never_retuned` |
| Retuneo: library options; Max Formless on weapons | `Bellstrike`, `PathLibrary` | `test_momentum_and_affinity_only_with_bellstrike`, `test_on_weapons_the_path_max_is_formless` |
| Tuneo y líneas de origen: origin-only lines never roll | no library lists them | `test_an_origin_only_line_never_rolls` |
| Retuneo, "Qué no puede salir": the current line | `CannotRollCurrentLine` | `test_bracer_e_with_silkbind_only_power`, `test_colgante_g_with_bellstrike_leaves_momentum_or_crit` and the other real-case tests |
| Retuneo, "Qué no puede salir": lines already rolled out | `CannotRollExcludedOutcome` (sheet column `Excluidas en R`) | `test_disco_f_before_step_38_could_only_roll_max`, `test_bracer_e_with_silkbind_only_power` |
| Retuneo, "Qué no puede salir": lines 2–5 already present | `LinesTwoToFiveAreDistinct` (checked on the result) | `test_piece_limits`, `test_bracer_htw_with_silkbind_leaves_max_silkbind_crit_power` |
| Retuneo, "Qué no puede salir": two path Max / two path Min | `AtMostOnePathMax`, `AtMostOnePathMin` | `test_two_path_max_never_roll`, `test_origin_piece_with_two_path_max_is_valid`, `test_at_most_one_path_min_rule` |
| Límites por pieza | `HelmAndChestLimit`, `MaxPhysAndPowerLimit`, `LinesTwoToFiveAreDistinct` | `test_piece_limits`, `test_max_phys_and_power_limit_rule`, `test_general_max_and_power_limit_is_covered_by_the_distinct_lines_rule` |
| Retuneo: choose the library with the fewest useless options | `library_odds` | `test_library_colgante_g`, `test_library_bracer_e`, `test_library_bracer_p_silkbind_better_than_bellstrike` |
| Verificación completa, step 4: "confirm in the in-game preview" when the history is unknown | `piece_variants` | `test_unknown_history_asks_to_confirm` |

## Known limitations

- "The line overwritten in the first retune" (Qué no puede salir) is not modeled: it is only
  excluded if the player lists it in `Excluidas en R`.
- `MaxPhysAndPowerLimit` can never trigger while lines 2–5 are distinct, and
  `AtMostOnePathMin` never triggers because no library rolls a path Min. Both are tested in
  isolation.
- Exclusions are per piece, not per library: an outcome listed in `Excluidas en R` is removed
  from every library.
- Every rule excludes; none only flags an outcome as doubtful. Odds assume every remaining
  option is equally likely.
- The 3-day wait between retunes is not modeled; it belongs to the steps in the sheet.
