"""tools/translate_template.py builds the English template from the Spanish one, and the committed
English template is the one it builds."""
import html
import importlib.util
import re
import zipfile
from pathlib import Path

import pytest
from fixture_paths import HERE

REPOSITORY = Path(HERE).parent
TRANSLATE_SCRIPT = REPOSITORY / "tools" / "translate_template.py"
SPANISH_TEMPLATE = REPOSITORY / "plantilla" / "wwm-hoja-de-builds.xlsx"
ENGLISH_TEMPLATE = REPOSITORY / "plantilla" / "wwm-builds-sheet.xlsx"
ENGLISH_TABS = ["Summary", "Builds", "Inventory", "Steps", "History", "Comparison", "Guides",
                "How to use", "Dropdown options"]
# Letters only Spanish uses; none may be left in the English template.
SPANISH_LETTERS = re.compile(r"[áéíóúñ¿¡«»]", re.IGNORECASE)


def load_translate_script():
    spec = importlib.util.spec_from_file_location("translate_template", TRANSLATE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def built_template(tmp_path_factory):
    output = tmp_path_factory.mktemp("template") / "english.xlsx"
    load_translate_script().translate_template(SPANISH_TEMPLATE, output)
    return output


def parts(path):
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def texts(path):
    """Shared strings, formulas, computed values and validation messages of every sheet, unescaped."""
    found = []
    for name, data in parts(path).items():
        if name == "xl/sharedStrings.xml" or name.startswith("xl/worksheets/sheet"):
            xml = data.decode("utf-8")
            found += [html.unescape(text) for text in re.findall(r"<(?:t|f|v)(?:\s[^>]*)?>(.*?)</(?:t|f|v)>", xml, re.S)]
            found += [html.unescape(text) for text in
                      re.findall(r'\s(?:errorTitle|error|promptTitle|prompt)="([^"]*)"', xml)]
    return found


def test_the_committed_english_template_is_the_one_the_tool_builds(built_template):
    assert parts(built_template) == parts(ENGLISH_TEMPLATE), \
        "Run python tools/translate_template.py after changing the Spanish template"


def test_tabs_are_in_english_in_the_same_order(built_template):
    workbook = parts(built_template)["xl/workbook.xml"].decode("utf-8")
    assert re.findall(r'<sheet [^>]*?name="([^"]*)"', workbook) == ENGLISH_TABS


def test_no_spanish_text_is_left(built_template):
    spanish = [text for text in texts(built_template) if SPANISH_LETTERS.search(text)]
    assert spanish == []


def test_formulas_refer_only_to_english_tabs(built_template):
    referenced = {tab for text in texts(built_template) for tab in re.findall(r"'([^']+)'!", text)}
    assert referenced and referenced <= set(ENGLISH_TABS)


def test_dynamic_array_formulas_survive(built_template):
    english, spanish = parts(built_template), parts(SPANISH_TEMPLATE)
    assert english["xl/metadata.xml"] == spanish["xl/metadata.xml"]

    def dynamic_cells(files):
        return sum(data.count(b' cm="') for name, data in files.items() if name.startswith("xl/worksheets/"))
    assert dynamic_cells(english) == dynamic_cells(spanish) > 0


def test_search_keeps_six_letters_for_the_steps_formula():
    translations = load_translate_script().FORMULA_TEXTS
    assert len(translations["BUSCAR"]) == len("BUSCAR")


def test_an_unknown_spanish_text_stops_the_tool(tmp_path):
    source = tmp_path / "spanish.xlsx"
    with zipfile.ZipFile(SPANISH_TEMPLATE) as original, zipfile.ZipFile(source, "w") as copy:
        for item in original.infolist():
            data = original.read(item)
            if item.filename == "xl/sharedStrings.xml":
                data = data.replace(b"<t>Tier</t>", b"<t>Nivel</t>")
            copy.writestr(item, data)
    module = load_translate_script()
    with pytest.raises(module.UnknownText, match="Nivel"):
        module.translate_template(source, tmp_path / "english.xlsx")


def test_an_unknown_formula_text_stops_the_tool():
    module = load_translate_script()
    with pytest.raises(module.UnknownText, match="Pendientes"):
        module.translate_formula('IF(A1="Pendientes",1,0)')
