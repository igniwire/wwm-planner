# Optimizer tests

```
pip install -e ".[test]"
python3 -m pytest -q
```

The suite is moving to the layout in `docs/test-plan.md`: one `.feature` per capability in
`features/`, its steps and the Test Data Builders (`steps/builders.py`) in `steps/`, and
properties and cross-checks in `unit/`. Each scenario is tagged with the `SKILL.md` rule it checks
(`@R-COUNT-01`, see the traceability matrix).

| File | What it checks |
|---|---|
| `features/line_counting.feature` | Line counting against the guide (being filled in). |
| `test_oracle.py` | The tool's count matches the sheet's `Resumen` tab (changes, extra and missing). |
| `test_rules.py` | Retune and piece rules, with real cases from the player's history and what the in-game preview showed. Also the library recommendation. |
| `unit/test_properties.py` | What every result must satisfy: 8 pieces and 40 lines, Crit, Precision and godstats never missing, never worse than today, priority between profiles. |
| `unit/test_brute_force_cross_check.py` | On small random inventories, the solver finds the same minimum as trying every combination. |
| `test_edge_cases.py` | Bad data: clear errors, never a made-up answer. |
| `test_regressions.py` | Bugs that happened once and must not come back. |
| `test_build_skill.py` | The skill zip holds `SKILL.md` and a copy of the optimizer that runs from `scripts/`, and is reproducible. |

## Testing with your own sheet

Export the sheet as `.xlsx` and put it in `tests/fixtures/real/`. The oracle test picks it up and compares the tool's count with your sheet's `Resumen` tab.

To tell the optimizer what already rolled on each R line, add a column **`Excluidas en R`** to the `Inventario` tab with the outcomes that already rolled, comma-separated. If you do not know, write `?`: retunes of that piece are flagged "confirm in the in-game preview".

`fixtures/sample_sheet_rev181.xlsx` is a sample snapshot built by `make_fixture.py`.
