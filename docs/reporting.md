# reporting

## Responsibility

`ReportPresenter` turns a list of `ProfileResult`s into the plain-text report (English) that
Claude reads and explains to each player in their own language. It decides only the format:
every number and decision comes from `verification`.

## Public API

| Name | Kind | What it does |
|---|---|---|
| `ReportPresenter` | presenter | `render(verification) -> str`. Each retune lists every library that can roll it with its odds (`Variant.odds`, computed by `retuning`). |
| `format_odds(odds)` | function | A `LibraryOdds` → `"1 in 4"`, or `"1 in 4–5"` when flagged outcomes make the number of options uncertain. |
| `format_score(score)`, `format_best_on(dimensions)` | functions | The full score line; "every dimension" or the dimension names (`DIMENSION_NAMES`). |
| `deviation_labels(alternative)` | function | `"Crit short by 1"`, `"loses 1 DMG vs Boss (godstat)"`. |
| `same_score_text(count)` | function | `"+1 option with the same values"`, or "+more than 9 …" past `MAX_SAME_SCORE_COUNTED`. |
| `describe_variant(variant)` | function | `"as it is"` or `"line 3 Agility → Power"`. |
| `effect_text(effect, numbers)` | function | `"also improves 3. Healer PvP (3 → 2)"` or `"makes 5. Tanque PvE worse (2 → 3)"`. |
| `format_counts(counts)` | function | `{'Power': 2, 'Max Phys': 1}` → `"2 Power, 1 Max Phys"`, most first then by name, as in the sheet's `Summary` tab. |

## Report format

One block per profile, numbered in priority order (the number is information and is repeated
wherever another profile is named); inside, the alternatives lettered A, B, C…; then the
conflicts:

```
## <n>. <profile>: today <n> → possible <best possible> · guaranteed <best guaranteed>[ · on hold: no retunes proposed]
   A. possible <n> · guaranteed <n> · moved <n> · godstats lost <n> · Crit/Precision short <n> · added to others <n> · flagged retunes <n>
      best on: <dimensions | every dimension>
      Crit short by <n> · loses <n> <line> (godstat)
      if the retunes roll: missing <counts> · extra <counts>
      equip <piece> instead of <piece>
      retune <piece>: line <k> <old> → <new> [<library> 1 in <fewest>–<most> · …]
         confirm in the in-game preview: <reason>
         also improves <n>. <profile> (<a> → <b>)
         makes <n>. <profile> worse (<a> → <b>)
      +<n> options with the same values
   best on <dimension>: see alternative not shown
## Shared-piece conflicts between the A alternatives (the player decides)
   <piece>: <n>. <profile> wants as it is · <n>. <profile> wants line <k> <old> → <new>
```

The score line always shows every dimension. "if the retunes roll:" appears only when the
alternative has retunes.

Lines after the header appear only when they apply. A build on hold says so in its header, so a
report with no retunes for it is not read as "there are none".

## Invariants

- Every proposed retune names its libraries and the odds of each.
- A retune whose outcome a soft rule flags is followed by one "confirm in the in-game preview"
  line per flag, with its reason. No confidence level: the player checks the in-game preview.
- Counts are always sorted the same way, so two runs give the same text.
- Every alternative shows the full score line; every capped line or godstat under the guide has
  a label.

## Game rules implemented

Sections refer to `skill/wwm-planner/SKILL.md`; the last row is a ground rule in `CLAUDE.md`.

| SKILL.md section | Where in the code | Tests |
|---|---|---|
| Retuneo, "Antes de cada retuneo": say which library to use and what can roll | `_retune_lines` (with `Variant.odds`, `format_odds`) | `report_content.feature`: "Every retune names each library with its odds" |
| Verificación completa, step 4: "confirm in the in-game preview" with its reason | `_retune_lines` | `retune_rules.feature` (the flags); `report_content.feature`: "An outcome that may not roll…" |
| Verificación completa, step 2: show how a retune changes every other profile, with the priority as information | `_alternative_lines`, `effect_text` | `priority_and_shared_pieces.feature`: "A retune states its effect…" |
| Reglas de trabajo: a shared piece has one configuration; the player decides | `_conflict_lines` | `priority_and_shared_pieces.feature`: "A piece the A alternatives configure differently is a conflict…" |
| Verificación completa, step 5: Crit/Precision short and godstat loss labeled | `deviation_labels` | `alternatives.feature` "An option short of a capped line or a godstat…"; `report_content.feature`: "Every deviation from the guide is labeled" |
| `CLAUDE.md` ground rule 6: every retune says its library and odds | `_retune_lines` | `report_content.feature`: "Every retune names each library with its odds" |

## Known limitations

- Plain text only; no structured output (JSON) for other tools.
- Odds assume every option a library can roll on that line is equally likely.
- `report_content.feature` checks single lines on one-profile inventories; the layout as a whole
  (indents, order of blocks) is checked only by reading the sample sheet's report.
