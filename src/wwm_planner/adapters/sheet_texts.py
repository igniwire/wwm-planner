"""The words the blank sheet shows the player: titles, headers and help (English, like the
rest of the template). Names of tabs and headers are in sheet_schema.py."""
from __future__ import annotations

SUMMARY_TITLE = 'Profile summary (all computed: do not type here, except the names in column A, On hold and Path)'
CHECK_PATH = 'Check: choose the Path (last column)'
DUPLICATE_PIECES_LABEL = 'Duplicate piece names'
DIFFERENCE_TABLE_LABEL = 'Line (+ extra, − missing)'
CALCULATED_CELL_TITLE = 'Calculated cell'
CALCULATED_CELL_MESSAGE = 'This cell is calculated: do not type here. What you type goes in the white cells; see "How to use".'
COMPARISON_HELP_TITLE = 'How to read it'
COMPARISON_HELP = "Write in B1 the exact name of a profile (as in Summary). There must be 8 marked pieces and 40 lines. One change = one extra line plus one missing line. It counts today's state: pending retunes are not included."
GUIDES_HELP: tuple[str, ...] = ('How to fill in the guides', "One column per profile (the names come from Summary). Enter how many lines of each type that build's guide asks for; the total must be 40.", 'Every profile, PvE or PvP, has its own guide: write its column.', "If the player's sets give or take Crit or Precision compared with the guide's sets, adjust that profile's guide here (for example, +1 Crit if a Crit set is missing).", 'Formless has no row: Max Formless counts as the Max, and Min Formless as the Min, of the path chosen in the Summary column "Path".', "Sources: note below each build's guide, with its patch and date.")

# (topic, text) rows of the help tab; {first_profile_row} and {last_profile_row} are filled in.
HELP_ROWS: tuple[tuple[str, str], ...] = (("What you write and what you don't",
  'White: you write it. Lime green: what you fill in first (your profiles in Summary). Light grey: '
  'it is calculated; if you type there, the sheet warns you. The dark tabs are filled in; the grey ones '
  'are only read. If you leave an empty row between profiles in Summary, Claude warns you before '
  'checking.'),
 ('What it is for',
  "This sheet keeps your builds' data: pieces, guides, steps and counts. The game rules and the "
  "method are in the wwm-planner skill; each build's decisions, in your plan."),
 ('Getting started',
  '1) In Summary, column A (rows {first_profile_row} to {last_profile_row}), write your profiles '
  'in priority order over the example names (for example "Jade PvE"), and clear the example names '
  'you do not use, with no empty row between profiles. The other headers update by themselves and '
  'an unused slot stays blank. In the last column, Path, choose the path each build uses. 2) In '
  "Guides, enter how many lines of each type each profile's "
  'guide asks for (40 in total). 3) In Inventory, enter your pieces and mark 8 per profile. 4) '
  'Before uploading the sheet to Claude, open it and save it: that computes the Summary.'),
 ('Summary',
  "One profile per row, in priority order: pieces, lines, today's changes, what is extra and what "
  'is missing. Everything is a formula except the names, On hold ("Yes" if the build is on '
  'hold; empty or "No" if not) and Path (the path the build uses: its Formless lines count as '
  'that path\'s). "Check" must say OK (8 pieces and 40 '
  'lines); below it, the duplicate-name check and the detail per line.'),
 ('Builds',
  'Each profile with its status (from Summary), its 8 pieces and its pending steps below. '
  'Everything is a formula.'),
 ('Inventory',
  'One row per piece, sorted by slot (pieces in use first, then material). Slot, Tier, relay, the '
  '5 lines in game order, the R line (1 to 5), one checkbox per profile, in-game name, notes and '
  'values (with the attunement).'),
 ('Steps',
  'Only the pending steps (retunes, searches and EQUIP), sorted by profile priority, in their '
  'build\'s color. "For" holds the profiles separated by a comma and a space (Jade PvE, Jade PvP), '
  'with their exact names. "Available" says when the piece can be retuned again (3 days after '
  '"Last retune"; the game counts from the exact time). When the result comes out: note it, mark '
  'Done, update the piece in Inventory and move the row to History.'),
 ('History', 'The steps done or discarded, with their result or the reason.'),
 ('Comparison',
  'Write a profile in B1 to see, line by line, the guide, what you have and the difference.'),
 ('Guides',
  'Line totals of each guide, one column per profile. Every profile, PvE or PvP, has its own '
  'guide.'),
 ('Catalog',
  'The slots and lines the dropdowns offer. The light grey ones are fixed by the game. Add a new weapon '
  'or godstat below the last one, with its exact in-game name and its Kind, only after seeing it '
  'in the game; then ask Claude to update the sheet, so the dropdowns and the Guides rows include '
  'it.'),
 ('New piece',
  'Enter it in Inventory with the next free letter of its slot, without marking any profile, and '
  'ask Claude for the full verification with the whole inventory.'),
 ('Names',
  'Finished piece: "Slot · builds" with initials (for example Disc · J+H); with "PvP" at the end '
  'if it is only for the PvP profile. Material or with a pending step: slot and letter (Bracer O). '
  'Missing piece: "SEARCH [piece] for [build]".'))
HELP_HEADERS = ('Topic', 'How to use the sheet')

# What a build block says when no pending step is for it.
NO_PENDING_STEPS = "No pending steps"
