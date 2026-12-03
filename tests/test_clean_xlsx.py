"""tools/clean_xlsx.py removes personal metadata and reports words left in the file."""
import importlib.util
import zipfile
from pathlib import Path

import pytest
from fixture_paths import HERE

CLEAN_SCRIPT = Path(HERE).parent / "tools" / "clean_xlsx.py"

PERSONAL_NAME = "Jane Placeholder"
CONTENT_TYPES_XML = (
    '<Types><Override PartName="/docProps/core.xml" ContentType="core"/>'
    '<Override PartName="/docProps/custom.xml" ContentType="custom"/>'
    '<Override PartName="/xl/persons/person.xml" ContentType="person"/></Types>'
)
ROOT_RELATIONSHIPS = (
    '<Relationships><Relationship Id="rId1" Target="docProps/core.xml"/>'
    '<Relationship Id="rId2" Target="docProps/thumbnail.jpeg"/></Relationships>'
)
CORE_PROPERTIES_XML = (
    f'<cp:coreProperties><dc:creator>{PERSONAL_NAME}</dc:creator>'
    f'<cp:lastModifiedBy>{PERSONAL_NAME}</cp:lastModifiedBy>'
    '<dc:title>My builds</dc:title></cp:coreProperties>'
)
APP_PROPERTIES_XML = '<Properties><Company>Placeholder Inc</Company><Manager>Boss</Manager></Properties>'


def load_clean_script():
    spec = importlib.util.spec_from_file_location("clean_xlsx", CLEAN_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def dirty_xlsx(tmp_path):
    path = tmp_path / "dirty.xlsx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        archive.writestr("_rels/.rels", ROOT_RELATIONSHIPS)
        archive.writestr("docProps/core.xml", CORE_PROPERTIES_XML)
        archive.writestr("docProps/app.xml", APP_PROPERTIES_XML)
        archive.writestr("docProps/custom.xml", "<Properties/>")
        archive.writestr("docProps/thumbnail.jpeg", b"\xff\xd8")
        archive.writestr("xl/persons/person.xml", f"<person name='{PERSONAL_NAME}'/>")
        archive.writestr("xl/sharedStrings.xml", "<sst><si><t>Bracer E</t></si></sst>")
    return path


def read_parts(path):
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name).decode("utf-8") for name in archive.namelist()}


def test_personal_parts_are_removed(dirty_xlsx, tmp_path):
    cleaned = tmp_path / "clean.xlsx"
    load_clean_script().clean_xlsx(str(dirty_xlsx), str(cleaned), [])
    assert sorted(read_parts(cleaned)) == [
        "[Content_Types].xml", "_rels/.rels", "docProps/app.xml", "docProps/core.xml",
        "xl/sharedStrings.xml"]


def test_metadata_is_replaced_by_the_alias_or_emptied(dirty_xlsx, tmp_path):
    cleaned = tmp_path / "clean.xlsx"
    load_clean_script().clean_xlsx(str(dirty_xlsx), str(cleaned), [])
    parts = read_parts(cleaned)
    assert parts["docProps/core.xml"] == (
        "<cp:coreProperties><dc:creator>intelliwire</dc:creator>"
        "<cp:lastModifiedBy>intelliwire</cp:lastModifiedBy>"
        "<dc:title></dc:title></cp:coreProperties>")
    assert parts["docProps/app.xml"] == "<Properties><Company></Company><Manager></Manager></Properties>"


def test_references_to_removed_parts_are_dropped(dirty_xlsx, tmp_path):
    cleaned = tmp_path / "clean.xlsx"
    load_clean_script().clean_xlsx(str(dirty_xlsx), str(cleaned), [])
    parts = read_parts(cleaned)
    assert parts["[Content_Types].xml"] == (
        '<Types><Override PartName="/docProps/core.xml" ContentType="core"/></Types>')
    assert parts["_rels/.rels"] == (
        '<Relationships><Relationship Id="rId1" Target="docProps/core.xml"/></Relationships>')


def test_cell_content_is_kept(dirty_xlsx, tmp_path):
    cleaned = tmp_path / "clean.xlsx"
    load_clean_script().clean_xlsx(str(dirty_xlsx), str(cleaned), [])
    assert read_parts(cleaned)["xl/sharedStrings.xml"] == "<sst><si><t>Bracer E</t></si></sst>"


def test_a_word_left_in_the_file_is_reported(dirty_xlsx, tmp_path, capsys):
    cleaned = tmp_path / "clean.xlsx"
    exit_code = load_clean_script().main([str(dirty_xlsx), str(cleaned), "BRACER", "Jane"])
    assert exit_code == 1
    assert "'bracer' in xl/sharedStrings.xml" in capsys.readouterr().out


def test_no_warning_when_every_word_is_gone(dirty_xlsx, tmp_path, capsys):
    cleaned = tmp_path / "clean.xlsx"
    exit_code = load_clean_script().main([str(dirty_xlsx), str(cleaned), "Jane", "Placeholder"])
    assert exit_code == 0
    assert "None of the words to check is left." in capsys.readouterr().out


def test_missing_arguments_print_the_usage(capsys):
    assert load_clean_script().main(["only_input.xlsx"]) == 2
    assert "Usage: python3 -I tools/clean_xlsx.py" in capsys.readouterr().err
