# solving

## Responsibility

Given one profile and the inventory, finds its **alternatives**: one variant per slot (the
piece as it is, or after one retune), scored on seven dimensions where lower is better. An
alternative is kept when no other is equal or better on every dimension and better on one
(non-dominated). The guide is never relaxed: Crit, Precision and godstats are dimensions, not
constraints, so an option short of them is listed and labeled. Among selections with the same
score a tie-break picks one, and the others are counted.

It does not loop over profiles or build the report (`verification`, `reporting`).
Only `milp_solver.py` imports numpy and scipy.

## Dimensions

In table order (the best on each is shown first, in this order):

| Dimension | Counts |
|---|---|
| `guaranteed_changes` | changes with every piece as it is (no retune done) |
| `possible_changes` | changes if every retune rolls as wanted |
| `pieces_moved` | pieces not equipped today |
| `godstat_lines_lost` | godstat lines under the guide, if the retunes roll |
| `crit_precision_short` | Crit and Precision lines under the guide, if the retunes roll |
| `changes_added_to_others` | per retune, the changes it adds to every other profile it makes worse (approximate when two retunes hit the same profile) |
| `flagged_retunes` | retunes whose outcome a soft rule names as one that may not roll (not the incomplete-history flag, which names none) |

Library odds are information, not a dimension.

## Public API

| Name | Kind | What it does |
|---|---|---|
| `SelectionRequest` | value object | `profile`, `pieces` (the whole inventory; nothing is locked), `other_profiles`. |
| `Solver` | interface | `alternatives(request) -> tuple[Alternative, ...]`: non-dominated, at least the best on every dimension. Every profile slot has a candidate: validation guarantees an equipped piece in each. |
| `MilpSolver` | `Solver` | Production solver: mixed-integer linear programs (scipy `milp`). |
| `BruteForceSolver` | `Solver` | Test oracle: tries every combination and returns **every** non-dominated alternative. |
| `AlternativeScore` | value object | The seven dimensions; `values()`, `total`, `dominates(other)`. |
| `Alternative` | value object | `selection`, `score`, `missing`, `extra` (if the retunes roll), `swaps`, `effects`, `best_on`, `same_score_options`; `retunes`. |
| `Scorer` | class | Scores selections for one request, caching each variant's effect on other profiles; `score`, `tie_break`, `effects(variant)`, `added_to_others(variant)`. Both solvers use one per request. |
| `build_alternative(scorer, selection, score, same_score_options)` | function | The `Alternative` for a selection the solver already scored (missing, extra, swaps, effects from the scorer's cache). |
| `asked_godstats(guide)` | function | The godstats the guide asks for; only those count as lost (both solvers). |
| `rank_alternatives(found)` | function | `RankedAlternatives`: `shown` (up to `MAX_ALTERNATIVES`, the best on each dimension first, then by possible changes), `best_values`, `best_not_shown`. |
| `DIMENSIONS`, `MAX_ALTERNATIVES`, `MAX_SAME_SCORE_COUNTED` | constants | Table order; 5 shown; same-score options counted up to 9 (more is reported as "more than 9"). |
| `candidate_variants(request)` | function | Every option both solvers choose from (shared on purpose, so the cross-check tests the search, not the candidates). |
| `retune_can_help(variant, profile)` | function | False for a retune to a line the guide does not ask for, with Formless counted as the profile's path (never better on any dimension); left out to speed up the search. |
| `profile_slots(request)` | function | The profile's slots, in the order of its equipped pieces. |
| `candidates_in_slot(request, candidates, slot)` | function | `(index, variant)` for the candidates of that slot (both solvers). |
| `ProfileEffect` | value object | How a retune changes another profile that equips the piece today: `changes_before`, `changes_after`; `makes_worse`. |
| `effects_on_other_profiles(variant, pieces, other_profiles)` | function | Every other profile that equips the piece today whose change count the retune changes, either direction. |

## How `MilpSolver` searches

1. For each dimension in table order: the best on it that beats every alternative found so far
   on that dimension (none: one found already is the best).
2. Then, up to `MAX_ALTERNATIVES`, the best on possible changes that no found alternative
   dominates: one binary per found alternative and dimension ("at least 1 less here"), with a
   tight bound per dimension; a dimension already at its best value gets no binary.
3. Each search minimizes its dimension first (`primary_weight`), then the sum of all
   dimensions (`score_sum_weight`, which makes the result non-dominated), then the tie-break.
   Both weights are computed per request: `score_sum_weight` is one more than the largest
   tie-break the candidates can add up, and `primary_weight` exceeds `score_sum_weight` times
   the sum of the dimensions' upper bounds, so the order holds for any number of profiles.
4. For each alternative, other selections with exactly the same score are counted with no-good
   cuts, up to `MAX_SAME_SCORE_COUNTED + 1`.

On the rev 181 sample sheet the eight profiles take about 4 seconds.

## Invariants

- A selection has exactly one variant per profile slot and at most one variant per piece.
- Every alternative returned is non-dominated; the best value on every dimension is among them.
- With `MAX_ALTERNATIVES` or fewer non-dominated scores, `MilpSolver` finds them all
  (`BruteForceSolver` is the oracle).
- `possible_changes <= guaranteed_changes` for every non-dominated alternative.
- "No more options" means the solver proved it (infeasible). Any other end without a solution (a
  limit, numerical difficulties) raises `SolverError`: no option is hidden without a word.
- A profile `on_hold` gets only the pieces as they are (swaps included); its pieces stay available
  to the others, whose retunes still show their effect on it.
- Tie-break between equal scores, in order: no retune that makes another profile worse
  (`HARMFUL_RETUNE_EXTRA_COST`), no flagged outcome (`FLAGGED_OUTCOME_EXTRA_COST`), no retune
  (`RETUNE_COST`), retunes that also improve another profile (`NO_IMPROVEMENT_TO_OTHERS_COST`).
  Each weight exceeds the most the next ones can add up over 8 pieces (1, 9, 81, 729).
  Selections still tied after that are an arbitrary pick of the solver; the report counts the
  others ("+N options with the same values").
- "Flagged" means two things on purpose. The `flagged_retunes` dimension counts only flags that
  name the outcome (S1, S2, S4): an incomplete history (S3) says nothing about this outcome, so
  it must not make an option look worse than one with the same lines. The tie-break counts every
  flag, S3 included: between options that are otherwise equal, the one the player can trust
  without checking a preview comes first.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`.

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Verificación completa, step 1: every combination of 8 pieces with the whole inventory and every possible retune | `candidate_variants`, `MilpSolver` | `tests/unit/test_brute_force_cross_check.py` (completeness) |
| Verificación completa, step 4: guaranteed vs possible changes; flagged outcomes offered | `AlternativeScore`, `Scorer` | `alternatives.feature`; `test_properties.py::test_guaranteed_changes_never_count_a_retune` |
| Verificación completa, step 5: the guide is never relaxed; Crit/Precision short and godstat loss shown | `crit_precision_short`, `godstat_lines_lost` | `alternatives.feature` "An option short of a capped line or a godstat…"; `test_edge_cases.py::test_unreachable_crit_is_listed_short_not_refused` |
| Verificación completa, step 2: show how a retune changes other profiles | `changes_added_to_others`, `effects_on_other_profiles` | `test_regressions.py::test_retune_that_makes_another_profile_worse_is_shown_next_to_the_one_that_does_not` |
| Equal scores: prefer an outcome without flags | `FLAGGED_OUTCOME_EXTRA_COST` | `tests/unit/test_tie_break.py` |
| Equal scores: prefer a retune that also improves another profile (`SKILL.md`, Reglas de trabajo: show who improves) | `NO_IMPROVEMENT_TO_OTHERS_COST` | `test_tie_break.py::test_same_score_prefers_a_retune_that_also_improves_another_profile` |
| Verificación completa, step 2: no resources on builds on hold | `candidate_variants` (`on_hold`) | `test_properties.py::test_build_on_hold_gets_no_retunes` |

## Known limitations

- At most one retune per piece; a chain of retunes on the same piece is not explored.
- `changes_added_to_others` adds each retune's effect separately; two retunes on pieces the
  same other profile uses may add up differently. The report shows the exact per-retune effects.
- Same-score options that only differ by a retune `retune_can_help` leaves out are not counted.
- `BruteForceSolver` is exponential; use it only on small inventories.
- Pending steps (Verificación completa, step 3) are not modeled: the solver sees the inventory
  as it is today.
