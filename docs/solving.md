# solving

## Responsibility

Given one profile and the inventory, picks one variant per slot (the piece as it is, or after
one retune) that needs the fewest changes against the guide, never leaving Crit or Precision
under the guide and, when asked, keeping every godstat the guide wants. Among options with the
same change count it applies a tie-break.

It does not loop over profiles or build the report (`verification`, `reporting`).
Only `milp_solver.py` imports numpy and scipy.

## Public API

| Name | Kind | What it does |
|---|---|---|
| `SelectionRequest` | value object | `profile`, `pieces` (the whole inventory; nothing is locked), `other_profiles`, `keep_godstats`, `allow_retunes`. |
| `Solver` | interface | `solve(request) -> list[Variant]`, one per slot in the profile's slot order; raises `NoSolution`. |
| `MilpSolver` | `Solver` | Production solver: a mixed-integer linear program (scipy `milp`). |
| `BruteForceSolver` | `Solver` | Test oracle: tries every combination; minimizes changes only, ignores the tie-break. |
| `candidate_variants(request)` | function | Every option both solvers choose from (shared on purpose, so the cross-check tests the search, not the candidates). |
| `profile_slots(request)` | function | The profile's slots, in the order of its equipped pieces. |
| `ProfileEffect` | value object | How a retune changes another profile that equips the piece today: `changes_before`, `changes_after`; `makes_worse`. |
| `effects_on_other_profiles(variant, pieces, other_profiles)` | function | Every other profile that equips the piece today whose change count the retune changes, either direction. |
| `harms_other_profiles(…)` | function | Any of those effects makes a profile worse. |

## Invariants

- A selection has exactly one variant per profile slot and at most one variant per piece.
- Crit and Precision are never under the guide; with `keep_godstats`, neither is any godstat the
  guide asks for. If no combination allows it, `NoSolution`.
- A profile `on_hold`, or `allow_retunes=False`, gets only the pieces as they are.
- `MilpSolver` and `BruteForceSolver` reach the same change count on the same request.
- Tie-break, in order: no retune that makes another profile worse (`HARMFUL_RETUNE_EXTRA_COST`),
  then no outcome a soft rule flags (`FLAGGED_OUTCOME_EXTRA_COST`), then no retune
  (`RETUNE_COST`), then the pieces equipped today (`SWAP_COST`). A flagged outcome is still a
  valid option: the flag only breaks ties.
  `MISSING_LINE_COST` is larger than every tie-break cost a selection can add up, so fewer
  changes always wins.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`.

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Verificación completa, step 1: every combination of 8 pieces with the whole inventory and every possible retune | `candidate_variants`, `MilpSolver` | `test_brute_force_cross_check.py` |
| Verificación completa, step 5: Crit and Precision never under the guide; godstat loss only with the player's choice | `MilpSolver._bounds`, `BruteForceSolver._meets_constraints` (`keep_godstats`) | `test_properties.py::test_crit_precision_and_godstats_never_missing`, `test_edge_cases.py::test_impossible_guide_raises_no_solution` |
| With equal changes, prefer the option that makes no other profile worse (owner decision, 2026-11-30: a tie-break until alternatives are listed) | `HARMFUL_RETUNE_EXTRA_COST` | `test_regressions.py::test_tie_break_built_case` |
| Retunes cannot be undone: prefer equipping a piece over retuning (owner decision, `CLAUDE.md`) | `RETUNE_COST` | `test_regressions.py::test_same_changes_prefers_equipping_another_piece_over_retuning` |
| Verificación completa, step 4: outcomes that may not roll are offered, flagged; with equal changes, prefer one without flags | `FLAGGED_OUTCOME_EXTRA_COST` | `tests/unit/test_tie_break.py::test_same_changes_prefers_an_outcome_no_soft_rule_flags` |
| Verificación completa, step 2: no resources on builds on hold | `candidate_variants` (`on_hold`) | `test_properties.py::test_build_on_hold_gets_no_retunes` |

## Known limitations

- One alternative per request: the best one by change count and tie-break. Several alternatives
  per profile are not offered yet.
- At most one retune per piece; a chain of retunes on the same piece is not explored.
- `BruteForceSolver` is exponential; use it only on small inventories.
- Pending steps (Verificación completa, step 3) are not modeled: the solver sees the inventory
  as it is today.
