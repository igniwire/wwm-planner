# verification

## Responsibility

`BuildVerifier` runs the full verification: it validates the input, then solves every profile
in priority order over the shared inventory and collects one `ProfileResult` per profile, with
the change counts, the selection, what is missing or extra, the swaps, and the information the
player needs to decide (godstat trade-off, retunes that make other profiles worse).

It does not read the sheet or format text (`adapters`, `reporting`), and it does not know how
the solver works: it receives any `Solver` and uses `MilpSolver` by default.

## Public API

| Name | Kind | What it does |
|---|---|---|
| `BuildVerifier(solver=None)` | service | `verify(pieces, profiles) -> list[ProfileResult]`, in the order of `profiles` (highest priority first). |
| `ProfileResult` | value object | `profile_name`, `current_changes`, `best_changes`, `selection`, `missing`, `extra`, `changes_if_godstat_dropped`, `swaps` (unequip, equip), `made_worse` (piece → `ProfileMadeWorse`s), `changes_without_making_others_worse`; `retunes`. |

## Invariants

- Input is validated before anything is solved; bad data raises `DataError`.
- Every piece a profile selects is locked, as it ended up, for every lower-priority profile.
  Therefore a shared piece has a single configuration across all results.
- `best_changes <= current_changes`.
- `changes_if_godstat_dropped` is set only when dropping a godstat gives strictly fewer changes.
- `made_worse` lists only retunes this profile introduced (not locked ones);
  `changes_without_making_others_worse` is set only when `made_worse` is not empty.
- Lower-priority profiles are solved assuming the higher-priority retunes are done.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`.

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Verificación completa, step 1: each profile in priority order | `BuildVerifier.verify` | `test_properties.py::test_lower_priority_does_not_change_higher_priority_pieces`, `test_regressions.py::test_lower_priority_profile_cannot_retune_a_piece_a_higher_one_kept` |
| Reglas de trabajo: a shared piece has a single configuration | locking in `verify` | `test_properties.py::test_a_shared_piece_has_a_single_configuration` |
| Verificación completa, step 2: a retune that makes a lower-priority profile worse is shown, with the option without it; lower profiles assume it is done | `made_worse`, `changes_without_making_others_worse` | `test_regressions.py::test_retune_that_makes_a_lower_priority_profile_worse_is_reported`, `test_healer_pvp_retunes_bracer_e_which_also_improves_wings` |
| Verificación completa, step 5: if the option with fewer changes loses a godstat, show both | `changes_if_godstat_dropped` | not tested (the solver side is covered by `test_brute_force_cross_check.py` with `keep_godstats` on and off) |
| Never worse than today | `best_changes` | `test_properties.py::test_never_worse_than_today`, `test_expected_result_rev181` |

## Known limitations

- Priority is a lock today: a lower-priority profile can never change a piece a higher one
  selected. This is expected to change.
- One result per profile; alternatives are not offered yet.
- Default construction imports `MilpSolver`, so importing `verification` pulls in scipy even
  when another solver is passed.
- Pending steps (Verificación completa, step 3) and the comparison against the current plan
  (step 6) are left to Claude and the player.
