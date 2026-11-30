"""Genera fixtures/sample_sheet_rev181.xlsx: foto de la hoja de builds (rev 181, 28/11/2026)
con la misma estructura que el .xlsx que exporta la hoja. Resumen trae los valores que
calculaba la hoja en esa revisión: son el oráculo de test_oraculo.py.
Uso: python3 make_fixture.py
"""
import os
import openpyxl

# nombre: (slot, relay, R, excluidas en R, líneas). relay: Si = relayeada (congelada).
INV = {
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

# Piezas con el historial de la R incompleto («?» en la columna Excluidas en R).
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
# Resumen de la hoja en la rev 181 (cambios, sobra, falta).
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
GUIDES = {  # columnas con valores en la hoja; los PvP de Jade, Tanque y Wings son fórmulas
 'Jade PvE': {'Max Phys': 12, 'Power': 8, 'Crit': 9, 'Agility': 1, 'Precision': 1, 'Momentum': 1, 'All Martial': 2, 'All Mystic': 2, 'DMG vs Boss': 2, 'Fan %': 1, 'Umbrella %': 1},
 'Tanque PvE': {'Max Phys': 12, 'Power': 10, 'Crit': 6, 'Precision': 2, 'Momentum': 3, 'Affinity': 1, 'Max Formless / Max Stonesplit': 1, 'All Martial': 2, 'DMG vs Boss': 2, 'Mo Blade %': 1},
 'Healer PvE': {'Max Phys': 12, 'Power': 10, 'Crit': 7, 'Agility': 3, 'Precision': 2, 'Min Phys': 1, 'All Mystic': 2, 'DMG vs Boss': 2, 'Fan %': 1},
 'Wings PvE': {'Max Phys': 12, 'Power': 8, 'Crit': 8, 'Agility': 3, 'Precision': 3, 'Momentum': 1, 'All Martial': 2, 'DMG vs Boss': 2, 'Art of Drum': 1},
 'Healer PvP': {'Max Phys': 12, 'Power': 10, 'Crit': 7, 'Agility': 3, 'Precision': 2, 'Min Phys': 1, 'All Mystic': 2, 'Vs. Player': 2, 'Fan %': 1},
}
GUIDE_COLS = ['Jade PvE', 'Tanque PvE', 'Healer PvE', 'Wings PvE', 'Healer PvP', 'Jade PvP', 'Tanque PvP', 'Wings PvP']
RELAY = {'Si': 'Sí', 'No': 'No', 'Origen': 'De origen'}


def build(path):
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = 'Resumen'
    ws.append(['Resumen de perfiles (todo calculado: no se escribe a mano)']); ws.append([])
    ws.append(['Perfil', 'Piezas', 'Líneas', 'Cambios hoy', 'Sobra', 'Falta', 'Control'])
    for p in ORDER:
        ch, so, fa = SUMMARY[p]
        ws.append([p, 8, 40, ch, so, fa, 'OK'])
    inv = wb.create_sheet('Inventario')
    inv.append(['Pieza', 'Slot', 'Tier', 'Relay', 'Línea 1', 'Línea 2', 'Línea 3', 'Línea 4', 'Línea 5',
                'Línea R'] + ORDER + ['Nombre en el juego', 'Notas', 'Excluidas en R'])
    for name, (slot, relay, r, excl, lines) in INV.items():
        ex = ', '.join(list(excl) + (['?'] if name in UNKNOWN_R else []))
        inv.append([name, slot, 100, RELAY[relay]] + lines.split(',') + [r]
                   + [name in MARKS[p] for p in ORDER] + [None, None, ex or None])
    g = wb.create_sheet('Guías')
    g.append(['Línea'] + GUIDE_COLS)
    for i, row in enumerate(GUIDE_ROWS, start=2):
        vals = []
        for col, p in enumerate(GUIDE_COLS):
            if p in GUIDES:
                vals.append(GUIDES[p].get(row))
            else:
                src = openpyxl.utils.get_column_letter(GUIDE_COLS.index(p[:-3] + 'PvE') + 2)
                vals.append(f'=IF($A{i}="DMG vs Boss","",IF($A{i}="Vs. Player",SUM({src}$23:{src}$24),IF({src}{i}="","",{src}{i})))')
        g.append([row] + vals)
    g.append(['Total'])
    wb.save(path)


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sample_sheet_rev181.xlsx')
    build(out)
    print('ok:', out)
