# verification

## Responsibility

`BuildVerifier` runs the full verification: it validates the input, then solves every profile
with the whole shared inventory and collects one `ProfileResult` per profile, with the change
counts, the selection, what is missing or extra, the swaps, and the information the player needs
to decide: how each retune changes the other profiles, the godstat trade-off, and the shared
pieces the proposals configure differently (`SharedPieceConflict`).

No piece is locked by another profile. Priority is information for the player (the report
numbers the profiles), never a constraint.

It does not read the sheet or format text (`adapters`, `reporting`), and it does not know how
the solver works: it receives any `Solver` and uses `MilpSolver` by default.

## Public API

| Name | Kind | What it does |
|---|---|---|
| `BuildVerifier(solver=None)` | service | `verify(pieces, profiles) -> Verification`. |
| `Verification` | value object | `profiles` (one `ProfileResult` each, in the order given: priority) and `conflicts`. |
| `ProfileResult` | value object | `profile_name`, `current_changes`, `best_changes`, `selection`, `missing`, `extra`, `changes_if_godstat_dropped`, `swaps` (unequip, equip), `effects` (piece → `ProfileEffect`s); `retunes`. |
| `SharedPieceConflict` | value object | `piece_name` and `proposals`: (profile name, variant) for every profile whose proposal uses the piece. |
| `shared_piece_conflicts(results)` | function | Pieces whose proposed lines differ between profiles. |

## Invariants

- Input is validated before anything is solved; bad data raises `DataError`.
- Each profile is solved with every other profile as `other_profiles`; the order of the list
  never changes a profile's result.
- `best_changes <= current_changes`.
- `changes_if_godstat_dropped` is set only when dropping a godstat gives strictly fewer changes.
- `effects` lists, for each retune, every other profile that equips the piece today and whose
  change count it changes (measured with that profile's pieces today), either direction.
- Every piece two proposals configure differently is in `conflicts`, and only those.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`. Scenarios are in
`tests/features/priority_and_shared_pieces.feature` (PS).

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Verificación completa, steps 1 and 2: every profile with the whole inventory; no piece is locked | `BuildVerifier.verify` | PS "A retune is proposed even when a higher-priority profile wants the piece as it is", "The priority order does not change any proposal"; `test_properties.py::test_priority_order_does_not_change_any_result` |
| Verificación completa, step 2: show how a retune changes every other profile | `effects` (`effects_on_other_profiles`) | PS "A retune states its effect on every other profile…"; `test_regressions.py::test_healer_pvp_retunes_bracer_e_which_also_improves_wings` |
| Reglas de trabajo: a shared piece has one configuration; the player decides | `shared_piece_conflicts` | PS "A piece the proposals configure differently is a conflict…"; `test_properties.py::test_every_shared_piece_configured_two_ways_is_a_reported_conflict` |
| Verificación completa, step 2: no resources on builds on hold | `candidate_variants` (`on_hold`) | PS "A build on hold gets no retunes of its own"; `test_properties.py::test_build_on_hold_gets_no_retunes` |
| Verificación completa, step 5: if the option with fewer changes loses a godstat, show both | `changes_if_godstat_dropped` | not tested (the solver side is covered by `test_brute_force_cross_check.py` with `keep_godstats` on and off) |
| Never worse than today | `best_changes` | `test_properties.py::test_never_worse_than_today`, `test_expected_result_rev181` |

## Known limitations

- One result per profile; alternatives are not offered yet.
- Effects are measured against each other profile's pieces today, not against its proposal.
- Default construction imports `MilpSolver`, so importing `verification` pulls in scipy even
  when another solver is passed.
- Pending steps (Verificación completa, step 3) and the comparison against the current plan
  (step 6) are left to Claude and the player.
