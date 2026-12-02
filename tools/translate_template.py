"""Build the English spreadsheet template from the Spanish one.

Usage: python tools/translate_template.py [spanish.xlsx] [english.xlsx]
       (defaults: plantilla/wwm-hoja-de-builds.xlsx -> plantilla/wwm-builds-sheet.xlsx)

The Spanish template is the source: change it, then run this tool. It edits the XML parts
directly, because opening and saving with openpyxl would drop the dynamic array formulas
(FILTER, HSTACK, CHOOSEROWS: the cm= attribute and xl/metadata.xml).

Every text in the sheet must be listed below, translated or kept: a text the tool does not
know stops it, so the English template never keeps Spanish by accident.
"""
from __future__ import annotations

import html
import re
import sys
import zipfile
from collections.abc import Callable, Mapping
from pathlib import Path
from xml.sax.saxutils import escape

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = REPOSITORY_ROOT / "plantilla" / "wwm-hoja-de-builds.xlsx"
DEFAULT_OUTPUT = REPOSITORY_ROOT / "plantilla" / "wwm-builds-sheet.xlsx"

SHARED_STRINGS_PART = "xl/sharedStrings.xml"
WORKBOOK_PART = "xl/workbook.xml"
WORKSHEET_PREFIX = "xl/worksheets/"

TAB_NAMES = {
    "Resumen": "Summary",
    "Builds": "Builds",
    "Inventario": "Inventory",
    "Pasos": "Steps",
    "Historial": "History",
    "Comparación": "Comparison",
    "Guías": "Guides",
    "Cómo usar": "How to use",
    "Dropdown options": "Dropdown options",
}

# Cell texts: Spanish -> English.
CELL_TEXTS = {
    # Resumen
    "Resumen de perfiles (todo calculado: no se escribe a mano, salvo los nombres de la columna A)":
        "Profile summary (all computed: do not type here, except the names in column A)",
    "Perfil (en orden de prioridad)": "Profile (in priority order)",
    "Piezas": "Pieces",
    "Líneas": "Lines",
    "Cambios hoy": "Changes today",
    "Sobra": "Extra",
    "Falta": "Missing",
    "Control": "Check",
    "Nombres de pieza repetidos": "Duplicate piece names",
    "Línea (+ sobra, − falta)": "Line (+ extra, − missing)",
    # Inventario and Builds
    "Pieza": "Piece",
    "Línea 1": "Line 1",
    "Línea 2": "Line 2",
    "Línea 3": "Line 3",
    "Línea 4": "Line 4",
    "Línea 5": "Line 5",
    "Línea R": "Line R",
    "Nombre en el juego": "In-game name",
    "Notas": "Notes",
    "Valores (orden del juego)": "Values (game order)",
    "Paso pendiente": "Pending step",
    "Línea a cambiar": "Line to change",
    "También sirve / efecto": "Also works / effect",
    # Pasos and Historial
    "Para": "For",
    "Estado": "Status",
    "Disponible": "Available",
    "Línea R hoy": "Line R today",
    "Buscar": "Looking for",
    "También sirve": "Also works",
    "Resultado": "Result",
    "Último retuneo": "Last retune",
    "Paso": "Step",
    # Comparación
    "Perfil": "Profile",
    "Guía": "Guide",
    "Piezas marcadas": "Pieces marked",
    "Cambios": "Changes",
    "Líneas contadas": "Lines counted",
    "Cómo leerlo": "How to read it",
    "Escribe en B1 el nombre exacto de un perfil (como figura en Resumen). Tiene que haber 8 piezas "
    "marcadas y 40 líneas. Un cambio = una línea que sobra más una que falta. Cuenta el estado de "
    "hoy: los retuneos pendientes no están incluidos.":
        "Write in B1 the exact name of a profile (as in Summary). There must be 8 marked pieces and "
        "40 lines. One change = one extra line plus one missing line. It counts today's state: "
        "pending retunes are not included.",
    "Línea": "Line",
    "Tienes": "You have",
    "Diferencia": "Difference",
    "Qué pasa": "What it means",
    # Guías
    "Solo de origen (†)": "Origin only (†)",
    "Sí": "Yes",
    "Cómo cargar las guías": "How to fill in the guides",
    "Una columna por perfil (los nombres salen de Resumen). Carga cuántas líneas de cada tipo pide "
    "la guía de esa build; el total tiene que dar 40.":
        "One column per profile (the names come from Summary). Enter how many lines of each type "
        "that build's guide asks for; the total must be 40.",
    "El perfil PvP usa la misma guía con Vs. Player en lugar de los DMG vs Boss.":
        "The PvP profile uses the same guide with Vs. Player instead of DMG vs Boss.",
    "Si los sets del jugador dan o quitan Crit o Precision respecto de los de la guía, ajusta aquí "
    "la guía de ese perfil (por ejemplo, +1 Crit si falta un set de Crit).":
        "If the player's sets give or take Crit or Precision compared with the guide's sets, adjust "
        "that profile's guide here (for example, +1 Crit if a Crit set is missing).",
    "Max Formless se cuenta en la fila «Max Formless / Max Stonesplit»: suma como el Max del camino "
    "del arma.":
        "Max Formless is counted in the \"Max Formless / Max Stonesplit\" row: it counts as the "
        "weapon path's Max.",
    "Fuentes: anota debajo la guía de cada build, con parche y fecha.":
        "Sources: note below each build's guide, with its patch and date.",
    # Cómo usar
    "Tema": "Topic",
    "Cómo usar la hoja": "How to use the sheet",
    "Qué se escribe y qué no": "What you write and what you don't",
    "Blanco: lo escribes tú. Amarillo: lo primero que se completa (tus perfiles en Resumen). Gris: "
    "se calcula solo; si escribes ahí, la hoja te avisa. Las pestañas verdes se completan; las "
    "grises solo se leen. Si dejas una fila vacía entre perfiles en Resumen, Claude te avisa antes "
    "de verificar.":
        "White: you write it. Yellow: what you fill in first (your profiles in Summary). Grey: it is "
        "calculated; if you type there, the sheet warns you. The green tabs are filled in; the grey "
        "ones are only read. If you leave an empty row between profiles in Summary, Claude warns "
        "you before checking.",
    "Para qué es": "What it is for",
    "Esta hoja guarda los datos de tus builds: piezas, guías, pasos y conteos. Las reglas del juego "
    "y el método están en la skill wwm-planner; las decisiones de cada build, en tu plan.":
        "This sheet keeps your builds' data: pieces, guides, steps and counts. The game rules and "
        "the method are in the wwm-planner skill; each build's decisions, in your plan.",
    "Primeros pasos": "Getting started",
    "1) En Resumen, columna A (filas 4 a 11), escribe tus perfiles en orden de prioridad (por "
    "ejemplo «Jade PvE»). Los demás encabezados se actualizan solos. 2) En Guías, carga cuántas "
    "líneas de cada tipo pide la guía de cada perfil (total 40). 3) En Inventario, carga tus piezas "
    "y marca 8 por perfil. 4) Antes de subir la hoja a Claude, ábrela y guárdala: así se calcula "
    "el Resumen.":
        "1) In Summary, column A (rows 4 to 11), write your profiles in priority order (for example "
        "\"Jade PvE\"). The other headers update by themselves. 2) In Guides, enter how many lines "
        "of each type each profile's guide asks for (40 in total). 3) In Inventory, enter your "
        "pieces and mark 8 per profile. 4) Before uploading the sheet to Claude, open it and save "
        "it: that computes the Summary.",
    "Resumen": "Summary",
    "Un perfil por fila, en orden de prioridad: piezas, líneas, cambios de hoy, qué sobra y qué "
    "falta. Todo es fórmula salvo los nombres. «Control» tiene que decir OK (8 piezas y 40 líneas); "
    "abajo, el control de nombres repetidos y el detalle por línea.":
        "One profile per row, in priority order: pieces, lines, today's changes, what is extra and "
        "what is missing. Everything is a formula except the names. \"Check\" must say OK (8 pieces "
        "and 40 lines); below it, the duplicate-name check and the detail per line.",
    "Cada perfil con su estado (sale de Resumen), sus 8 piezas y sus pasos pendientes debajo. Todo "
    "es fórmula.":
        "Each profile with its status (from Summary), its 8 pieces and its pending steps below. "
        "Everything is a formula.",
    "Inventario": "Inventory",
    "Una fila por pieza, ordenadas por slot (primero las que están en uso, después el material). "
    "Slot, Tier, relay, las 5 líneas en el orden del juego, la línea R (1 a 5), una casilla por "
    "perfil, nombre en el juego, notas y valores (con el attunement).":
        "One row per piece, sorted by slot (pieces in use first, then material). Slot, Tier, relay, "
        "the 5 lines in game order, the R line (1 to 5), one checkbox per profile, in-game name, "
        "notes and values (with the attunement).",
    "Pasos": "Steps",
    "Solo los pasos pendientes (retuneos, búsquedas y EQUIPAR), ordenados por la prioridad de los "
    "perfiles, con el color de su build. «Para» lleva los perfiles separados por coma, con el "
    "nombre exacto. «Disponible» avisa cuándo se puede volver a retunear (3 días desde «Último "
    "retuneo»; el juego cuenta desde la hora exacta). Cuando sale el resultado: anotarlo, marcar "
    "Hecho, actualizar la pieza en Inventario y pasar la fila a Historial.":
        "Only the pending steps (retunes, searches and EQUIP), sorted by profile priority, in their "
        "build's color. \"For\" holds the profiles separated by commas, with their exact names. "
        "\"Available\" says when the piece can be retuned again (3 days after \"Last retune\"; the "
        "game counts from the exact time). When the result comes out: note it, mark Done, update "
        "the piece in Inventory and move the row to History.",
    "Historial": "History",
    "Los pasos hechos o descartados, con su resultado o el motivo.":
        "The steps done or discarded, with their result or the reason.",
    "Comparación": "Comparison",
    "Escribe en B1 un perfil para ver línea por línea la guía, lo que tienes y la diferencia.":
        "Write a profile in B1 to see, line by line, the guide, what you have and the difference.",
    "Guías": "Guides",
    "Totales de líneas de cada guía, una columna por perfil. Por defecto, el PvP usa la misma guía "
    "con Vs. Player en lugar de los DMG vs Boss; si quieres otra, escribe la columna del perfil "
    "PvP.":
        "Line totals of each guide, one column per profile. By default, PvP uses the same guide with "
        "Vs. Player instead of DMG vs Boss; to use another one, write the PvP profile's column.",
    # The warning of the calculated cells (data validation title and message).
    "Celda calculada": "Calculated cell",
    "Esta celda se calcula sola: no se escribe acá. Lo que escribes va en las celdas blancas; mira "
    "«Cómo usar».":
        "This cell is calculated: do not type here. What you type goes in the white cells; see "
        "\"How to use\".",
    "Pieza nueva": "New piece",
    "Cárgala en Inventario con la próxima letra libre de su slot, sin marcar ningún perfil, y "
    "pídele a Claude la verificación completa con todo el inventario.":
        "Enter it in Inventory with the next free letter of its slot, without marking any profile, "
        "and ask Claude for the full verification with the whole inventory.",
    "Nombres": "Names",
    "Pieza terminada: «Slot · builds» con iniciales (por ejemplo Disco · J+H); con «PvP» al final "
    "si es solo del perfil PvP. Material o con paso pendiente: slot y letra (Bracer O). Pieza que "
    "falta: «BUSCAR [pieza] para [build]».":
        "Finished piece: \"Slot · builds\" with initials (for example Disc · J+H); with \"PvP\" at "
        "the end if it is only for the PvP profile. Material or with a pending step: slot and letter "
        "(Bracer O). Missing piece: \"SEARCH [piece] for [build]\".",
    # Dropdown options: slots, relay, step status
    "Abanico": "Fan",
    "Paraguas": "Umbrella",
    "Lanza": "Spear",
    "Tambor": "Drum",
    "Disco": "Disc",
    "Colgante": "Pendant",
    "Casco": "Helm",
    "Pechera": "Chest",
    "De origen": "Origin",
    "Pendiente": "Pending",
    "Hecho": "Done",
    "Descartado": "Discarded",
    # Left over in the shared strings, no cell uses them (duplicates of Mo Blade and Spear).
    "Espada": "Mo Blade",
    "Lanza larga": "Spear",
}

# Cell texts that are the same in both languages: line names, profile names, English slots.
KEPT_CELL_TEXTS = frozenset({
    "Slot", "Tier", "Relay", "Builds", "Total", "No", "Mo Blade", "Greaves", "Bracer",
    "Build 1 PvE", "Build 1 PvP", "Build 2 PvE", "Build 2 PvP",
    "Build 3 PvE", "Build 3 PvP", "Build 4 PvE", "Build 4 PvP",
    "Max Phys", "Power", "Crit", "Agility", "Precision", "Min Phys", "Momentum", "Affinity",
    "Max Formless / Max Stonesplit", "Max Formless", "Max Stonesplit", "Max Silkbind",
    "Min Silkbind", "Max Bellstrike", "Min Bellstrike", "Max Bamboocut", "Min Stonesplit",
    "Min Bamboocut", "Min Formless", "All Martial", "All Mystic", "Single-Target Mystic",
    "Area Mystic", "DMG vs Boss", "Vs. Player", "Fan %", "Umbrella %", "Mo Blade %",
    "Art of Drum", "Body", "Physical Defense", "Max HP",
})

# Text inside formulas ("..." literals) and in the values the formulas last computed.
FORMULA_TEXTS = {
    "Revisar: hay nombres repetidos en Inventario": "Check: duplicate piece names in Inventory",
    "Revisar: ": "Check: ",
    " piezas y ": " pieces and ",
    " líneas (tienen que ser 8 y 40)": " lines (must be 8 and 40)",
    "Cambios hoy: ": "Changes today: ",
    " · Sobra: ": " · Extra: ",
    " · Falta: ": " · Missing: ",
    "Sin pasos pendientes": "No pending steps",
    "Pendiente": "Pending",
    # 6 letters, like BUSCAR: the Steps formula compares LEFT(step, 6).
    "BUSCAR": "SEARCH",
    "Ya se puede": "Available now",
    "Desde el ": "From ",
    "Sobra ": "Extra ",
    "Falta ": "Missing ",
}
KEPT_FORMULA_TEXTS = frozenset({"OK", "Max Formless", "Max Stonesplit", "Max Formless / Max Stonesplit"})


class UnknownText(ValueError):
    """A text in the Spanish template that this tool neither translates nor keeps."""


def translate_cell_text(text: str) -> str:
    if text in CELL_TEXTS:
        return CELL_TEXTS[text]
    if text in KEPT_CELL_TEXTS:
        return text
    raise UnknownText(f"Cell text not in CELL_TEXTS or KEPT_CELL_TEXTS: {text!r}")


def translate_formula_literal(text: str) -> str:
    if text in FORMULA_TEXTS:
        return FORMULA_TEXTS[text]
    if text in KEPT_FORMULA_TEXTS or not re.search(r"[^\W\d_]", text):
        return text
    raise UnknownText(f"Formula text not in FORMULA_TEXTS or KEPT_FORMULA_TEXTS: {text!r}")


def translate_tab_reference(name: str) -> str:
    if name not in TAB_NAMES:
        raise UnknownText(f"Formula refers to an unknown tab: {name!r}")
    return TAB_NAMES[name]


def translate_formula(formula: str) -> str:
    """Translate the tab references ('Resumen'!A1) and the "..." literals of one formula."""
    formula = re.sub(r"'([^']+)'!", lambda match: f"'{translate_tab_reference(match.group(1))}'!", formula)
    return re.sub(r'"([^"]*)"', lambda match: f'"{translate_formula_literal(match.group(1))}"', formula)


def translate_computed_value(value: str) -> str:
    """A value a formula last computed: replace every Spanish formula text it contains."""
    for spanish in sorted(FORMULA_TEXTS, key=len, reverse=True):
        value = value.replace(spanish, FORMULA_TEXTS[spanish])
    return value


def escape_xml(text: str) -> str:
    return escape(text, {'"': "&quot;"})


def replace_xml_text(xml: str, pattern: str, translate: Callable[[str], str]) -> str:
    """Translate group 2 of every match of pattern (group 1 and 3 are kept around it)."""
    def replace(match: re.Match[str]) -> str:
        return match.group(1) + escape_xml(translate(html.unescape(match.group(2)))) + match.group(3)
    return re.sub(pattern, replace, xml, flags=re.S)


def translate_shared_strings(xml: str) -> str:
    if "<r>" in xml or "<rPh" in xml:
        raise UnknownText("Rich text in the shared strings: this tool only handles plain text")
    return replace_xml_text(xml, r"(<t(?:\s[^>]*)?>)(.*?)(</t>)", translate_cell_text)


def translate_worksheet(xml: str) -> str:
    # Titles and messages of data validations (the warning on calculated cells).
    xml = replace_xml_text(xml, r'(\s(?:errorTitle|error|promptTitle|prompt)=")([^"]*)(")',
                           translate_cell_text)
    xml = replace_xml_text(xml, r"(<(?:f|formula|formula1|formula2)(?:\s[^>]*)?>)(.*?)(</(?:f|formula|formula1|formula2)>)",
                           translate_formula)
    return replace_xml_text(xml, r'(<c [^>]*t="str"[^>]*>(?:(?!</c>).)*?<v>)(.*?)(</v>)', translate_computed_value)


def translate_workbook(xml: str) -> str:
    return replace_xml_text(xml, r'(<sheet [^>]*?name=")([^"]*)(")', translate_tab_reference)


def translate_part(name: str, xml: str) -> str:
    if name == SHARED_STRINGS_PART:
        return translate_shared_strings(xml)
    if name == WORKBOOK_PART:
        return translate_workbook(xml)
    if name.startswith(WORKSHEET_PREFIX) and name.endswith(".xml"):
        return translate_worksheet(xml)
    return xml


def translate_template(source: Path, output: Path) -> None:
    parts: Mapping[zipfile.ZipInfo, bytes]
    with zipfile.ZipFile(source) as source_zip:
        parts = {item: source_zip.read(item) for item in source_zip.infolist()}
    translated = {item: translate_part(item.filename, data.decode("utf-8")).encode("utf-8")
                  if item.filename.endswith((".xml", ".rels")) else data
                  for item, data in parts.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w") as output_zip:
        for item, data in translated.items():
            output_zip.writestr(item, data)


def main(arguments: list[str]) -> int:
    if len(arguments) > 2:
        print(__doc__.splitlines()[2], file=sys.stderr)
        return 2
    source = Path(arguments[0]) if arguments else DEFAULT_SOURCE
    output = Path(arguments[1]) if len(arguments) > 1 else DEFAULT_OUTPUT
    try:
        translate_template(source, output)
    except UnknownText as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Built {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
