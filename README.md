# wwm-planner

**English** · [Español](README.es.md)

A Claude skill and a spreadsheet to build and maintain gear builds in **Where Winds Meet** when several builds share the same inventory.

The work that used to be done by hand (counting lines against the guide, deciding what to retune, which library to use, which piece to look for) is done by Claude following a fixed method, while the spreadsheet keeps the record.

## What it does

- Counts the 40 lines of each build against the guide it follows and tells you how many changes away it is.
- Handles several builds and profiles (PvE and PvP) that share pieces: for every retune it shows which other builds get better or worse, with your **priority order** as information, and you decide.
- Plans retunes: which line to change, which library to use and what can roll.
- Checks every new piece against your **whole** inventory, spare material included, and suggests where it goes.
- Keeps a list of pending steps (retunes, pieces to look for, gear swaps) and a history of what was done.

## What's included

| Folder | Contents |
|---|---|
| `skill/wwm-planner/` | The skill (`SKILL.md`): game rules and working method |
| `plantilla/` | The blank spreadsheet (`.xlsx`) with inventory, builds, steps, history, comparison and guides |

The skill and the spreadsheet are written in Spanish. Claude reads them without trouble and **answers in the player's language**, so you can talk to it in English.

## Getting started

### 1. Install the skill

- **Claude (web, desktop or app):** zip the `skill/wwm-planner` folder and upload it in the Skills section of Claude's settings.
- **Claude Code:** copy the `skill/wwm-planner` folder to `~/.claude/skills/`.

### 2. Set up the spreadsheet

Open `plantilla/wwm-hoja-de-builds.xlsx` in **Google Sheets** or **Excel 365**. It uses newer functions (`FILTER`, `HSTACK`, `CHOOSEROWS`) that don't work in older Excel versions or in every LibreOffice version.

1. In **Resumen** (Summary), replace the profile names (yellow cells) with yours, in priority order. The rest of the sheet takes them from there.
2. In **Guías** (Guides), enter how many lines of each type each profile's guide asks for (they must add up to 40).
3. In **Inventario** (Inventory), enter your pieces, or ask Claude to enter them from screenshots.

The **Cómo usar** (How to use) tab explains each part.

### 3. Work with Claude

Ask things like:

- "Check my builds and tell me how many changes away each one is."
- "I got this piece, is it useful?" (with a screenshot)
- "Which retunes can I do today?"

Before setting anything up, Claude will ask which builds you use, which guide each one follows and your priority order.

## Important

- **Retunes and relays can't be undone.** Always check the in-game preview before confirming: if it doesn't match what Claude said, the preview wins.
- Guides change with every patch: note where you got each one and its date.
- The game rules in the skill were gathered by playing and may become outdated. If you find something that changed, please open an *issue*.

## Disclaimer and liability

Fan-made project, not affiliated with the developers or publishers of Where Winds Meet. Game names and elements belong to their respective owners.

This skill and the spreadsheet are provided **as is, without warranty of any kind**. Claude's recommendations may contain mistakes, and game rules may change with any patch. **Each player decides what to do in their own account and does so at their own risk.** The author is not liable for spent resources, lost pieces, unwanted retunes or relays, or any other damage or loss resulting from the use of this project.

## License

[MIT](LICENSE) © 2026 intelliwire.
