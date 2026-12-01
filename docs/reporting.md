# reporting

## Responsibility

`ReportPresenter` turns a list of `ProfileResult`s into the plain-text report (English) that
Claude reads and explains to each player in their own language. It decides only the format:
every number and decision comes from `verification`.

## Public API

| Name | Kind | What it does |
|---|---|---|
| `ReportPresenter` | presenter | `render(results, pieces=None) -> str`. With `pieces`, each retune lists every library that can roll it with its odds; without, only the library names. |
| `format_odds(odds)` | function | A `LibraryOdds` → `"1 in 4"`, or `"1 in 4–5"` when flagged outcomes make the number of options uncertain. |
| `format_counts(counts)` | function | `{'Power': 2, 'Max Phys': 1}` → `"2 Power, 1 Max Phys"`, most first then by name, as in the sheet's `Resumen` tab. |

## Report format

One block per profile, in priority order:

```
## <profile>: today <n> → best possible <m>
   missing <counts> · extra <counts>
   equip <piece> instead of <piece>
   retune <piece>: line <k> <old> → <new> [<library> 1 in <fewest>–<most> · …]
      confirm in the in-game preview: <reason> (<confidence>)
      makes <profile> worse (<a> → <b>): player decides; lower-priority profiles below assume this retune is done
   without making lower-priority profiles worse: <n | no option>
   dropping a godstat would lower it to <n>
```

Lines after the header appear only when they apply.

## Invariants

- Every proposed retune names its libraries; with `pieces`, also the odds of each.
- A retune whose outcome a soft rule flags is followed by one "confirm in the in-game preview"
  line per flag, with its reason and confidence (`likely`, `uncertain`).
- Counts are always sorted the same way, so two runs give the same text.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`; the last row is a ground rule in `CLAUDE.md`.

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Retuneo, "Antes de cada retuneo": say which library to use and what can roll | `_retune_lines` (with `library_odds`, `format_odds`) | `library_recommendation.feature` (odds text through `format_odds`); the full retune line is not tested |
| Verificación completa, step 4: "confirm in the in-game preview" with its confidence | `_retune_lines` | `retune_rules.feature` (the flags); the rendered line is not tested |
| Verificación completa, steps 2 and 5: show who gets worse and the godstat trade-off | `_profile_lines` | `test_regressions.py::test_retune_that_makes_a_lower_priority_profile_worse_is_reported` (who gets worse; the godstat line is not tested) |
| `CLAUDE.md` ground rule 6: every retune says its library and odds | `_retune_lines` | not tested in the rendered text |

## Known limitations

- Plain text only; no structured output (JSON) for other tools.
- Odds assume every option a library can roll on that line is equally likely.
- The rendered text is tested only for the profile header, the "makes … worse" lines and
  `format_counts`: the swap, retune, odds, "(confirm in the in-game preview)" and godstat lines
  are not.
