# wwm-planner

**English** · [Español](README.es.md) · [Project page](https://igniwire.github.io/wwm-planner/)

Many builds, one inventory: wwm-planner helps you make them fit in **Where Winds Meet**. It's a Claude skill and a spreadsheet, free and open source.

The work that used to be done by hand (counting lines against the guide, deciding what to retune, which library to use, which piece to look for) is done by Claude following a fixed method, while the spreadsheet keeps the record.

## What it does

- Counts the 40 lines of each build against the guide it follows and tells you how many changes away it is.
- Handles several builds and profiles (PvE and PvP) that share pieces: for every retune it shows which other builds get better or worse, with your **priority order** as information, and you decide.
- Plans retunes: which line to change, which library to use, what can roll and the odds of each library.
- Runs a bundled optimizer that tries every combination of your inventory and shows up to 5 options per build, side by side: changes guaranteed and possible, pieces moved, and anything short of the guide (Crit, Precision, godstats) labeled. It never decides for you.
- Checks every new piece against your **whole** inventory, spare material included, and suggests where it goes.
- Keeps a list of pending steps (retunes, pieces to look for, gear swaps) and a history of what was done.
- Grows with you and with the game: the sheet's `Catalog` tab lists the weapons and godstats, and Claude rebuilds the sheet when you need more profiles or a new weapon appears, keeping everything you wrote.

## What's included

| Folder | Contents |
|---|---|
| `skill/wwm-planner/` | The skill (`SKILL.md`): game rules and working method |
| `template/` | The blank spreadsheet (`.xlsx`, in English) with inventory, builds, steps, history, comparison and guides |
| `src/wwm_planner/` | The optimizer the skill runs (Python), with its documentation in `docs/` |
| `tools/build_skill.py` | Builds the skill zip: `SKILL.md` plus a copy of the optimizer |

The skill is written in Spanish and the spreadsheet in English. Claude reads both without trouble and **answers in the player's language**, so you can talk to it in English.

## Getting started

### 1. Install the skill

Download [`wwm-planner.zip`](https://github.com/igniwire/wwm-planner/releases/latest/download/wwm-planner.zip) from the latest release. Don't unzip it.

- **Claude (web or desktop):**
  1. In Settings > Capabilities, turn on "Code execution and file creation" (or "Create and edit files"): the optimizer is Python.
  2. In Explore > Plugins, click Add, choose "Upload plugin" and upload `wwm-planner.zip` as it is. If your sidebar still shows Customize instead: Customize > Skills > "+" > "+ Create skill" > "Upload a skill".
  3. Check that "Wwm planner" shows up under Your plugins.
  4. In a new chat, write "Use wwm-planner: check everything". Claude first checks that the skill works and tells you its version.

  **Already have it installed?** Claude doesn't replace the old version: you end up with both. Remove the old one from Your plugins before uploading the new one. Your sheet is not affected.

  On Team and Enterprise plans, an admin has to allow skills and code execution. Claude's menu names may change.
- **Claude Code:** skills uploaded in claude.ai sync when you use the same account (Claude Code 2.1.273 or later; `/skills` lists them). You can also unzip `wwm-planner.zip` into `~/.claude/skills/`.

The optimizer needs `numpy`, `scipy` and `openpyxl` where Claude runs it; if they are missing, Claude tells you and asks before checking by hand.

To build the zip from the source instead, with Python 3.10 or newer, run `python tools/build_skill.py` from the repository folder: it writes `dist/wwm-planner.zip`. Don't zip the folder by hand: the skill bundles the optimizer.

### 2. Bring your data

You don't have to fill in the spreadsheet by hand. Bring your data as you have it (your own sheet, a video of your inventory, screenshots of each piece, a list) and Claude fills in the template `template/wwm-planner-sheet.xlsx` and hands it back in the conversation. **Check it against the game**: every piece, every profile box and every guide. Claude can make mistakes copying data, and you are the one who confirms it is right. After that, Claude updates the sheet with every change and tells you what it changed.

To fill it in yourself, open the template in **Google Sheets**, **Excel** (2010 or later) or **LibreOffice**:

1. In **Summary**, write your profile names over the example ones (lime green cells, up to 8), in priority order, and clear the example names you don't use, with no empty row between profiles. The rest of the sheet takes them from there; an unused slot stays blank. In the **Path** column, choose each build's path.
2. In **Guides**, enter how many lines of each type each profile's guide asks for (they must add up to 40).
3. In **Inventory**, enter your pieces.

White cells are yours, lime green ones come first and light grey ones are calculated. The **How to use** tab explains each part.

### 3. Work with Claude

In the first conversation, Claude introduces itself, explains how the work goes and asks what the sheet doesn't say (which builds you use, which guide each one follows, your priority order). Upload the last sheet Claude gave you at the start of every conversation.

Useful prompts (you can also ask in your own words):

| To | Write |
|---|---|
| See how every profile is doing | "Check everything" |
| Know what to do now | "What's the next step?" |
| Before a retune | "I'm about to retune [piece]" |
| After a retune | "I retuned [piece]: got [line]" (better with a screenshot) |
| Add a piece | "New piece" + screenshot |
| Add many pieces | "Load the pieces in this video" + a video of your inventory |
| Before a relay | "I'm about to relay [piece]" |
| See one profile | "How is [profile] doing?" |
| Change a guide or the priority | "The guide for [build] changed" / "Change the priority: …" |
| Get rid of a piece | "Can I recycle [piece]?" |

## Important

- **Retunes and relays can't be undone.** Always check the in-game preview before confirming: if it doesn't match what Claude said, the preview wins.
- Guides change with every patch: note where you got each one and its date.
- The game rules in the skill were gathered by playing and may become outdated. If you find something that changed, please open an *issue*.

## Disclaimer and liability

Fan-made project, not affiliated with the developers or publishers of Where Winds Meet. Game names and elements belong to their respective owners.

This skill and the spreadsheet are provided **as is, without warranty of any kind**. Claude's recommendations may contain mistakes, and game rules may change with any patch. **Each player decides what to do in their own account and does so at their own risk.** The author is not liable for spent resources, lost pieces, unwanted retunes or relays, or any other damage or loss resulting from the use of this project.

## License

[MIT](LICENSE) © 2026 igniwire.
