# retuning

## Responsibility

Answers three questions about a single piece: which lines a retune can roll on each of its
lines (and which of them may not roll), which library gives the best odds for a wanted line,
and which piece it can become with one retune (its *variants*).

It does not choose pieces, count changes against a guide or decide anything for the player:
the solver uses the variants, and the report shows the odds and the flags. It knows nothing
about the sheet, scipy or pytest.

Modules: `libraries.py` (Strategy: one class per library), `rules.py` (Specification: one
class per rule), `outcomes.py` (functions that combine both).

## Hard and soft rules

- A **hard rule** (`HardRetuneRule`) means the game never rolls the outcome. The outcome is not
  offered. What each library can roll is also a hard rule; it lives in `libraries.py`.
- A **soft rule** (`SoftRetuneRule`) means the outcome may not roll: it was learned by playing,
  or it depends on a history the sheet may not have. The outcome is still offered, with a
  `RetuneFlag` (its reason), and the player checks it in the in-game preview. There is no
  confidence level: the preview answers for certain, so a guess adds nothing (owner, 2026-12-09).

Soft rules only add flags; they never take an outcome away. Turning a soft rule into a hard one
needs the owner's approval: it hides options from the player.

## Public API

| Name | Kind | What it does |
|---|---|---|
| `Library` | abstract class | A retune library; `options(slot)` returns what it can roll on that slot. |
| `Bellstrike`, `Silkbind`, `Bamboocut`, `Stonesplit` | `Library` | The four libraries. The last three share `PathLibrary` (Max Formless on weapons). |
| `LIBRARIES`, `LIBRARY_NAMES` | constants | All libraries, in tie-break order. |
| `RetuneCandidate` | value object | One possible retune: `piece`, `line_number`, `outcome`; derives `current_line`, `other_lines_two_to_five` and `resulting_lines`. |
| `HardRetuneRule`, `HARD_RETUNE_RULES` | class, constant | `is_satisfied_by(candidate)`; every hard rule must hold. |
| `SoftRetuneRule`, `SOFT_RETUNE_RULES` | class, constant | `flags(candidate)` and `flag()`; each has a `reason` and `names_the_outcome`. |
| `RetuneOutcome` | value object | `line`, `libraries` that can roll it, `flags`. |
| `LibraryOdds` | value object | `library`, `hits`, `fewest_options`, `most_options`. Defined in `domain/variant.py` (a `Variant` carries its odds); re-exported here. |
| `retune_is_allowed(candidate)` | function | Every hard rule holds. |
| `retune_flags(candidate)` | function | The flags of the soft rules that apply. |
| `retune_outcomes(piece, line_number)` | function | `{outcome: RetuneOutcome}` for that line. |
| `library_odds(piece, line_number, wanted)` | function | `[LibraryOdds]` for the libraries that can roll `wanted` on that line, best first. |
| `piece_variants(piece)` | function | The piece as it is plus every one-retune variant, each with its flags and odds (`library_odds` for its outcome). |

## Odds

`hits` is the number of wanted outcomes a library can roll on that line. The number of options
is a range: `most_options` counts every outcome offered; `fewest_options` leaves out the
outcomes a flag names (a wanted outcome always counts). The incomplete-history flag names no
outcome in particular (`names_the_outcome` false), so it does not narrow the range. The report
shows "1 in 4", or "1 in 4–5" when the two differ. Libraries are sorted by the odds with the
most options, then with the fewest, then in `LIBRARIES` order. Odds are information for the
player, not a criterion the solver uses.

## Invariants

- The first variant of `piece_variants` is always the piece as it is (`is_retune` false).
- A relayed piece has exactly one variant.
- No variant retunes line 1; with an R line, every retune variant is on that line.
- An outcome is listed only for the libraries whose `options(slot)` include it.
- Adding a recorded exclusion, marking the history unknown or dropping a soft rule never
  removes an outcome (`tests/unit/test_metamorphic.py`).
- `library_odds` never returns a library with zero hits; `fewest_options <= most_options`.
- Every retune variant of a piece whose R-line history is unknown has the incomplete-history flag.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`, "Reglas del juego". Scenarios are in
`tests/features/retune_rules.feature` (RR), `library_recommendation.feature` (LR) and
`game_fidelity.feature` (GF).

| SKILL.md section | Where in the code | Kind | Tests |
|---|---|---|---|
| Retuneo: line 1 is never retuned | `LineOneIsNeverRetuned` | hard | RR "Line 1 is never retuned"; `data_validation.feature`: "A piece has 5 lines, a known slot and its R line on 2 to 5" |
| Retuneo: only the R line can be retuned again | `OnlyTheRetunedLineAgain` | hard | RR "Once a piece has an R line…" |
| Relay: a relayed piece is frozen | `RelayedPieceIsNeverRetuned` | hard | RR "A relayed piece is never retuned" |
| Retuneo, "Qué no puede salir": the current line | `CannotRollCurrentLine` | hard | RR "The current line never rolls"; GF |
| Retuneo: library options; Max Formless on weapons; path Min never rolls | `Bellstrike`, `PathLibrary` | hard | RR "Each library rolls only its list…", "Origin-only lines and path Min never roll"; LR "Momentum and Affinity…" |
| Tuneo y líneas de origen: origin-only lines never roll | no library lists them | hard | RR "Origin-only lines and path Min never roll" |
| Retuneo, "Qué no puede salir": another path Max may roll | no rule | — | RR "Another path Max may roll…" |
| Retuneo, "Qué no puede salir": a line already in lines 2–5 | `AlreadyInLinesTwoToFive` | soft (learned by playing) | RR "A line already in lines 2 to 5…", "Repeating line 1 is not flagged"; GF |
| Retuneo, "Qué no puede salir": lines already retuned out | `RecordedAsRetunedOut` (sheet column `Excluded in R`) | soft (history) | RR "An outcome recorded as already retuned out…"; GF |
| Retuneo, "Qué no puede salir": the line overwritten in the first retune; Verificación completa, step 4 | `IncompleteRetuneHistory` | soft (history) | RR "An incomplete R-line history…" |
| Límites por pieza: Helm and Chest (Max Phys and Power; a path Max may also be there) | `HelmAndChestLimit` | soft (learned by playing) | RR "A second Power on a Helm or Chest…" |
| Retuneo: choose the library with the fewest useless options | `library_odds` | — | LR (all scenarios) |

## Known limitations

- Exclusions are per piece, not per library: an outcome listed in `Excluded in R` is flagged
  for every library, while the in-game legend says "from this Retuning library", because the
  game has varied from piece to piece. The player checks it in the preview.
- "The line overwritten in the first retune" is not in the sheet; it is covered only by the
  incomplete-history flag.
- Odds assume every remaining option is equally likely.
- Whether Bellstrike rolls on weapons as listed has not been checked against a preview.
- The 3-day wait between retunes is not modeled; it belongs to the steps in the sheet.
