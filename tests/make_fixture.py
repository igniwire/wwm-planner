"""Build fixtures/sample_sheet_rev181.xlsx: a snapshot of the builds sheet (rev 181, 2026-11-28)
with the same structure as the .xlsx the sheet exports. Its Resumen tab holds the values the
sheet computed in that revision: they are the oracle of test_oracle.py.

Usage: python3 tests/make_fixture.py

Sheet text (tab names, headers, piece and profile names, relay values) stays in Spanish, as in
the player's sheet.
"""
from __future__ import annotations

import os

import openpyxl
from openpyxl.utils import get_column_letter

# name: (slot, relay, R line, outcomes recorded in "Excluidas en R", lines 1-5).
# relay: Si = relayed (frozen), No = not relayed, Origen = origin piece.
INVENTORY = {
'Abanico K': ('Abanico','Si',None,[], 'Max Phys,Max Phys,Min Phys,Fan %,Crit'),
'Abanico · W': ('Abanico','No',3,['Max Formless'], 'Max Phys,Power,Momentum,Max Phys,Crit'),
'Abanico · J': ('Abanico','Si',2,[], 'Max Phys,Momentum,Fan %,Crit,Power'),
'Abanico F': ('Abanico','Si',5,[], 'Max Phys,Max Phys,Crit,Power,Agility'),
'Abanico · H+J PvP': ('Abanico','Si',5,[], 'Max Phys,Fan %,Crit,Max Phys,Power'),
'Abanico E': ('Abanico','No',None,[], 'Min Formless,Physical Defense,Agility,Fan %,Min Formless'),
'Abanico G': ('Abanico','No',None,[], 'Max Formless,Fan %,Max Formless,Min Formless,Precision'),
'Paraguas · H': ('Paraguas','No',5,[], 'Max Phys,Power,Max Phys,Max Formless,Agility'),
'Paraguas · J': ('Paraguas','Si',5,[], 'Max Phys,Umbrella %,Crit,Power,Max Phys'),
'Paraguas C': ('Paraguas','No',None,[], 'Agility,Umbrella %,Max Phys,Power,Crit'),
'Paraguas D': ('Paraguas','Origen',None,[], 'Max Phys,Crit,Physical Defense,Agility,Min Phys'),
'Tambor · W': ('Tambor','Origen',3,['Max HP','Power'], 'Max Phys,Art of Drum,Crit,Max Formless,Momentum'),
'Lanza · T': ('Lanza','No',5,[], 'Max Phys,Max Phys,Power,Affinity,Momentum'),
'Lanza B': ('Lanza','No',None,[], 'Momentum,Max Phys,Agility,Crit,Physical Defense'),
'Lanza C': ('Lanza','Origen',None,[], 'Momentum,Precision,Max Formless,Momentum,Crit'),
'Mo Blade · T': ('Mo Blade','No',3,['Min Phys','Momentum'], 'Momentum,Max Phys,Power,Mo Blade %,Max Formless'),
'Mo Blade A': ('Mo Blade','No',None,[], 'Momentum,Min Phys,Max Phys,Max Formless,Affinity'),
'Mo Blade B': ('Mo Blade','No',None,[], 'Momentum,Momentum,Precision,Crit,Body'),
'Mo Blade D': ('Mo Blade','No',None,[], 'Max Phys,Max Phys,Power,Precision,Max Formless'),
'Disco · J+H+T+W': ('Disco','Si',2,[], 'Max Phys,Max Phys,All Martial,Power,Crit'),
'Disco B': ('Disco','No',4,[], 'Max Phys,Crit,Agility,Max Phys,Max Silkbind'),
'Disco C': ('Disco','Si',5,[], 'Max Phys,All Martial,Max Phys,Min Phys,Power'),
'Disco D': ('Disco','Si',2,[], 'Max Phys,Max Phys,Max Silkbind,Power,Crit'),
'Disco E': ('Disco','Si',2,[], 'Max Phys,Crit,All Martial,Max Silkbind,Precision'),
'Disco · H': ('Disco','Origen',3,['Min Phys','Max Silkbind'], 'Max Phys,Power,Max Phys,Crit,Agility'),
'Disco G': ('Disco','Origen',None,[], 'Max Phys,Affinity,Crit,Momentum,Power'),
'Disco H': ('Disco','Origen',None,[], 'Max Phys,Power,Physical Defense,Precision,All Martial'),
'Colgante · H': ('Colgante','Si',5,[], 'Max Phys,Min Phys,Max Phys,Power,Agility'),
'Colgante · J+T+W': ('Colgante','Origen',5,[], 'Max Phys,Crit,Power,All Martial,Max Phys'),
'Colgante A': ('Colgante','No',5,[], 'Max Phys,Power,Max Phys,Crit,Agility'),
'Colgante C': ('Colgante','No',3,[], 'Max Phys,Max Phys,Crit,Max Silkbind,Power'),
'Colgante E': ('Colgante','No',None,[], 'Max Phys,Max Silkbind,Crit,Min Stonesplit,All Martial'),
'Colgante F': ('Colgante','Origen',None,[], 'Max Phys,Max Phys,All Martial,Min Silkbind,Max Stonesplit'),
'Colgante G': ('Colgante','Origen',4,['Max Stonesplit','Affinity'], 'Max Phys,All Martial,Max Phys,Max Bellstrike,Power'),
'Colgante B': ('Colgante','Origen',None,[], 'Min Phys,Crit,Min Phys,Agility,Physical Defense'),
'Casco · J+H': ('Casco','Si',4,[], 'Crit,Max Phys,All Mystic,Agility,Power'),
'Casco · T': ('Casco','Si',None,[], 'Crit,Precision,All Mystic,Power,Crit'),
'Casco D': ('Casco','Origen',4,['Max Bamboocut'], 'Crit,Affinity,Agility,Power,Max Phys'),
'Casco C': ('Casco','No',None,[], 'Crit,Max Stonesplit,Crit,Min Bamboocut,Single-Target Mystic'),
'Pechera · J+H': ('Pechera','Si',3,[], 'Crit,All Mystic,Power,Crit,Max Phys'),
'Pechera · T': ('Pechera','Si',3,[], 'Crit,Max Phys,Agility,Crit,Power'),
'Pechera · W': ('Pechera','Origen',5,['Min Bamboocut'], 'Precision,Max Phys,Crit,Power,Agility'),
'Pechera C': ('Pechera','No',None,[], 'Crit,Max Bellstrike,Single-Target Mystic,Crit,Momentum'),
'Pechera D': ('Pechera','No',None,[], 'Crit,Power,Min Silkbind,Max Bellstrike,Area Mystic'),
'Pechera F': ('Pechera','Origen',None,[], 'Affinity,All Mystic,Max Phys,Min Phys,Power'),
'Greaves · H': ('Greaves','Si',3,[], 'Precision,Vs. Player,Crit,Precision,Max Phys'),
'Greaves · W': ('Greaves','Si',2,[], 'Power,Max Phys,DMG vs Boss,Agility,Crit'),
'Greaves · J+T': ('Greaves','Si',4,[], 'Power,DMG vs Boss,Max Phys,Power,Crit'),
'Greaves · J PvP': ('Greaves','Si',None,[], 'Crit,Power,Max Phys,Crit,Vs. Player'),
'Greaves D': ('Greaves','No',None,[], 'Affinity,Power,Precision,Crit,Vs. Player'),
'Greaves E': ('Greaves','Origen',None,[], 'Crit,Crit,Max Stonesplit,Max Bellstrike,DMG vs Boss'),
'Greaves F': ('Greaves','No',None,[], 'Power,Momentum,Precision,Max Silkbind,Physical Defense'),
'Greaves I': ('Greaves','Origen',None,[], 'Precision,Body,DMG vs Boss,Precision,Max Bellstrike'),
'Bracer · H+T+W': ('Bracer','Origen',5,['Min Phys'], 'Power,Max Phys,Precision,DMG vs Boss,Agility'),
'Bracer E': ('Bracer','No',3,['Max Silkbind','Min Phys'], 'Power,Max Phys,Agility,Vs. Player,Crit'),
'Bracer · J': ('Bracer','Origen',3,['Max Silkbind','Agility','Power'], 'Precision,Min Phys,Crit,Max Phys,DMG vs Boss'),
'Bracer P': ('Bracer','Origen',5,['Min Bellstrike','Agility'], 'Power,Precision,Vs. Player,Momentum,Min Phys'),
'Bracer Q': ('Bracer','Origen',3,[], 'Crit,Crit,Power,Max Phys,Min Silkbind'),
'Bracer B': ('Bracer','No',4,[], 'Power,Min Phys,Precision,Power,Max Phys'),
'Bracer C': ('Bracer','Si',3,[], 'Power,Max Silkbind,Max Phys,Precision,Power'),
'Bracer D': ('Bracer','No',3,[], 'Power,Max Silkbind,Agility,Max Phys,Crit'),
'Bracer F': ('Bracer','No',None,[], 'Power,Max Silkbind,Min Silkbind,Min Phys,DMG vs Boss'),
'Bracer G': ('Bracer','No',None,[], 'Power,Min Phys,Momentum,Affinity,Max Silkbind'),
'Bracer H': ('Bracer','No',None,[], 'Power,DMG vs Boss,Max Bamboocut,Min Phys,Crit'),
'Bracer I': ('Bracer','No',None,[], 'Power,Precision,Affinity,Max Silkbind,Min Stonesplit'),
'Bracer J': ('Bracer','No',None,[], 'Power,Vs. Player,Affinity,Min Phys,Max Phys'),
'Bracer K': ('Bracer','No',None,[], 'Crit,Max Bellstrike,Power,Max Phys,Precision'),
'Bracer M': ('Bracer','Origen',None,[], 'Power,Crit,Power,Max Bamboocut,Max Silkbind'),
'Bracer N': ('Bracer','Origen',None,[], 'Crit,Max Bamboocut,Vs. Player,Max Bellstrike,Min Phys'),
'Bracer L': ('Bracer','Origen',None,[], 'Crit,Max Silkbind,Crit,Min Phys,Precision'),
'Bracer A': ('Bracer','Origen',None,[], 'Power,Min Phys,Max Phys,Power,Affinity'),
}

# Pieces whose R-line history is incomplete ("?" in the Excluidas en R column).
UNKNOWN_R = {'Paraguas · H', 'Lanza · T', 'Disco B', 'Colgante · J+T+W', 'Colgante A', 'Colgante C',
             'Bracer Q', 'Bracer B', 'Bracer D'}

ORDER = ['Jade PvE', 'Jade PvP', 'Healer PvP', 'Healer PvE', 'Tanque PvE', 'Wings PvE', 'Tanque PvP', 'Wings PvP']
MARKS = {
 'Jade PvE': ['Abanico · J', 'Paraguas · J', 'Disco · J+H+T+W', 'Colgante · J+T+W', 'Casco · J+H', 'Pechera · J+H', 'Greaves · J+T', 'Bracer · J'],
 'Jade PvP': ['Abanico · H+J PvP', 'Paraguas · J', 'Disco · J+H+T+W', 'Colgante · J+T+W', 'Casco · J+H', 'Pechera · J+H', 'Greaves · J PvP', 'Bracer P'],
 'Healer PvP': ['Abanico · H+J PvP', 'Paraguas · H', 'Disco · J+H+T+W', 'Colgante · H', 'Casco · J+H', 'Pechera · J+H', 'Greaves · H', 'Bracer E'],
 'Healer PvE': ['Abanico · H+J PvP', 'Paraguas · H', 'Disco · H', 'Colgante · H', 'Casco · T', 'Pechera · J+H', 'Greaves · J+T', 'Bracer · H+T+W'],
 'Tanque PvE': ['Lanza · T', 'Mo Blade · T', 'Disco · J+H+T+W', 'Colgante · J+T+W', 'Casco · T', 'Pechera · T', 'Greaves · J+T', 'Bracer · H+T+W'],
 'Wings PvE': ['Abanico F', 'Tambor · W', 'Disco · J+H+T+W', 'Colgante · J+T+W', 'Casco · T', 'Pechera · W', 'Greaves · W', 'Bracer · H+T+W'],
 'Tanque PvP': ['Lanza · T', 'Mo Blade · T', 'Disco · J+H+T+W', 'Colgante · J+T+W', 'Casco · J+H', 'Pechera · W', 'Greaves · J PvP', 'Bracer P'],
 'Wings PvP': ['Abanico F', 'Tambor · W', 'Disco · J+H+T+W', 'Colgante · J+T+W', 'Casco · J+H', 'Pechera · W', 'Greaves · H', 'Bracer E'],
}
# The sheet's Resumen tab in rev 181: (changes today, extra lines, missing lines).
SUMMARY = {
 'Jade PvE': (1, '1 Min Phys', '1 Max Phys'),
 'Jade PvP': (1, '1 Min Phys', '1 Max Phys'),
 'Healer PvP': (3, '1 Agility, 1 Max Formless / Max Stonesplit, 1 All Martial', '3 Power'),
 'Healer PvE': (2, '1 Agility, 1 Max Formless / Max Stonesplit', '1 Max Phys, 1 Power'),
 'Tanque PvE': (4, '1 Crit, 2 Agility, 1 All Mystic', '2 Max Phys, 1 Power, 1 Momentum'),
 'Wings PvE': (3, '1 Agility, 1 Max Formless / Max Stonesplit, 1 All Mystic', '2 Max Phys, 1 Power'),
 'Tanque PvP': (4, '2 Agility, 1 Min Phys, 1 All Mystic', '2 Max Phys, 2 Power'),
 'Wings PvP': (3, '1 Agility, 1 Max Formless / Max Stonesplit, 1 All Mystic', '1 Max Phys, 2 Power'),
}
GUIDE_ROWS = ['Max Phys', 'Power', 'Crit', 'Agility', 'Precision', 'Min Phys', 'Momentum', 'Affinity',
 'Max Formless / Max Stonesplit', 'Max Silkbind', 'Min Silkbind', 'Max Bellstrike', 'Min Bellstrike',
 'Max Bamboocut', 'Min Stonesplit', 'Min Bamboocut', 'Min Formless', 'All Martial', 'All Mystic',
 'Single-Target Mystic', 'Area Mystic', 'DMG vs Boss', 'Vs. Player', 'Fan %', 'Umbrella %',
 'Mo Blade %', 'Art of Drum', 'Body', 'Physical Defense', 'Max HP']
# Guide columns with values in the sheet; the PvP columns of Jade, Tanque and Wings are formulas
# that copy their PvE column (see pvp_guide_formula).
GUIDES = {
 'Jade PvE': {'Max Phys': 12, 'Power': 8, 'Crit': 9, 'Agility': 1, 'Precision': 1, 'Momentum': 1, 'All Martial': 2, 'All Mystic': 2, 'DMG vs Boss': 2, 'Fan %': 1, 'Umbrella %': 1},
 'Tanque PvE': {'Max Phys': 12, 'Power': 10, 'Crit': 6, 'Precision': 2, 'Momentum': 3, 'Affinity': 1, 'Max Formless / Max Stonesplit': 1, 'All Martial': 2, 'DMG vs Boss': 2, 'Mo Blade %': 1},
 'Healer PvE': {'Max Phys': 12, 'Power': 10, 'Crit': 7, 'Agility': 3, 'Precision': 2, 'Min Phys': 1, 'All Mystic': 2, 'DMG vs Boss': 2, 'Fan %': 1},
 'Wings PvE': {'Max Phys': 12, 'Power': 8, 'Crit': 8, 'Agility': 3, 'Precision': 3, 'Momentum': 1, 'All Martial': 2, 'DMG vs Boss': 2, 'Art of Drum': 1},
 'Healer PvP': {'Max Phys': 12, 'Power': 10, 'Crit': 7, 'Agility': 3, 'Precision': 2, 'Min Phys': 1, 'All Mystic': 2, 'Vs. Player': 2, 'Fan %': 1},
}
GUIDE_COLUMNS = ['Jade PvE', 'Tanque PvE', 'Healer PvE', 'Wings PvE', 'Healer PvP', 'Jade PvP', 'Tanque PvP', 'Wings PvP']
# The sheet's text in each template language. Written here by hand, not taken from the reader,
# so a test that reads both sheets checks the reader against the templates.
SHEET_TEXTS = {
    'es': {
        'summary_tab': 'Resumen', 'inventory_tab': 'Inventario', 'guides_tab': 'Guías',
        'summary_title': 'Resumen de perfiles (todo calculado: no se escribe a mano)',
        'summary_headers': ['Perfil', 'Piezas', 'Líneas', 'Cambios hoy', 'Sobra', 'Falta', 'Control'],
        'piece_headers': ['Pieza', 'Slot', 'Tier', 'Relay', 'Línea 1', 'Línea 2', 'Línea 3',
                          'Línea 4', 'Línea 5', 'Línea R'],
        'trailing_headers': ['Nombre en el juego', 'Notas', 'Excluidas en R'],
        'guide_header': 'Línea',
        'relay': {'Si': 'Sí', 'No': 'No', 'Origen': 'De origen'},
        'slots': {},
    },
    'en': {
        'summary_tab': 'Summary', 'inventory_tab': 'Inventory', 'guides_tab': 'Guides',
        'summary_title': 'Profile summary (all computed: do not type here)',
        'summary_headers': ['Profile', 'Pieces', 'Lines', 'Changes today', 'Extra', 'Missing', 'Check'],
        'piece_headers': ['Piece', 'Slot', 'Tier', 'Relay', 'Line 1', 'Line 2', 'Line 3',
                          'Line 4', 'Line 5', 'Line R'],
        'trailing_headers': ['In-game name', 'Notes', 'Excluded in R'],
        'guide_header': 'Line',
        'relay': {'Si': 'Yes', 'No': 'No', 'Origen': 'Origin'},
        'slots': {'Abanico': 'Fan', 'Paraguas': 'Umbrella', 'Tambor': 'Drum', 'Lanza': 'Spear',
                  'Disco': 'Disc', 'Colgante': 'Pendant', 'Casco': 'Helm', 'Pechera': 'Chest'},
    },
}

# Guías: row 1 is the header, so the first guide line is on row 2.
FIRST_GUIDE_ROW = 2
# Guías: the first profile column is B (column A holds the line names).
FIRST_PROFILE_COLUMN = 2
# Every piece in the sample sheet has the same tier.
PIECE_TIER = 100
PIECES_PER_PROFILE = 8
LINES_PER_PROFILE = 40


def guide_row(line: str) -> int:
    return FIRST_GUIDE_ROW + GUIDE_ROWS.index(line)


def pvp_guide_formula(profile: str, row: int) -> str:
    """The sheet's PvP guide copies the PvE column; DMG vs Boss becomes Vs. Player."""
    pve_column = get_column_letter(GUIDE_COLUMNS.index(profile.replace('PvP', 'PvE')) + FIRST_PROFILE_COLUMN)
    boss_row, player_row = guide_row('DMG vs Boss'), guide_row('Vs. Player')
    return (f'=IF($A{row}="DMG vs Boss","",IF($A{row}="Vs. Player",'
            f'SUM({pve_column}${boss_row}:{pve_column}${player_row}),'
            f'IF({pve_column}{row}="","",{pve_column}{row})))')


def add_summary_sheet(workbook: openpyxl.Workbook, text: dict) -> None:
    summary = workbook.active
    summary.title = text['summary_tab']
    summary.append([text['summary_title']])
    summary.append([])
    summary.append(text['summary_headers'])
    for profile in ORDER:
        changes, extra, missing = SUMMARY[profile]
        summary.append([profile, PIECES_PER_PROFILE, LINES_PER_PROFILE, changes, extra, missing, 'OK'])


def add_inventory_sheet(workbook: openpyxl.Workbook, text: dict) -> None:
    inventory = workbook.create_sheet(text['inventory_tab'])
    inventory.append(text['piece_headers'] + ORDER + text['trailing_headers'])
    for name, (slot, relay, r_line, excluded, lines) in INVENTORY.items():
        unknown_history = ['?'] if name in UNKNOWN_R else []
        excluded_in_r = ', '.join(list(excluded) + unknown_history)
        equipped_by = [name in MARKS[profile] for profile in ORDER]
        sheet_slot = text['slots'].get(slot, slot)
        inventory.append([name, sheet_slot, PIECE_TIER, text['relay'][relay]] + lines.split(',')
                         + [r_line] + equipped_by + [None, None, excluded_in_r or None])


def add_guides_sheet(workbook: openpyxl.Workbook, text: dict) -> None:
    guides = workbook.create_sheet(text['guides_tab'])
    guides.append([text['guide_header']] + GUIDE_COLUMNS)
    for line in GUIDE_ROWS:
        row = guide_row(line)
        values = [GUIDES[profile].get(line) if profile in GUIDES else pvp_guide_formula(profile, row)
                  for profile in GUIDE_COLUMNS]
        guides.append([line] + values)
    guides.append(['Total'])


def build_sample_sheet(path: str, language: str = 'es') -> None:
    """The committed fixture is the Spanish sheet; tests build the English one when they need it."""
    text = SHEET_TEXTS[language]
    workbook = openpyxl.Workbook()
    add_summary_sheet(workbook, text)
    add_inventory_sheet(workbook, text)
    add_guides_sheet(workbook, text)
    workbook.save(path)


if __name__ == '__main__':
    output = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sample_sheet_rev181.xlsx')
    build_sample_sheet(output)
    print('ok:', output)
