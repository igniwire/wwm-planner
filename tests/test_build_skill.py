"""The skill zip holds SKILL.md, the template and a copy of the optimizer that runs on its own."""
import importlib.util
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from fixture_paths import FIXTURE, HERE, TEMPLATE

BUILD_SCRIPT = Path(HERE).parent / "tools" / "build_skill.py"
SKILL = Path(HERE).parent / "skill" / "wwm-planner" / "SKILL.md"
# A file of the skill that SKILL.md names by its path inside the skill: `assets/...` or `scripts/...`.
SKILL_FILE_PATH = re.compile(r"`((?:assets|scripts)/[^`\s]+\.\w+)`")


def load_build_script():
    spec = importlib.util.spec_from_file_location("build_skill", BUILD_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def built_zip(tmp_path_factory):
    output = tmp_path_factory.mktemp("dist") / "wwm-planner.zip"
    names = load_build_script().build_skill_zip(output)
    return output, names


def test_zip_has_the_skill_license_and_package(built_zip):
    _, names = built_zip
    assert "wwm-planner/SKILL.md" in names
    assert "wwm-planner/LICENSE" in names
    assert "wwm-planner/scripts/wwm_planner/__main__.py" in names
    assert "wwm-planner/scripts/wwm_planner/retuning/rules.py" in names


def test_zip_has_the_blank_template_as_it_is_in_the_repository(built_zip):
    output, _ = built_zip
    with zipfile.ZipFile(output) as archive:
        assert archive.read("wwm-planner/assets/wwm-planner-sheet.xlsx") == Path(TEMPLATE).read_bytes()


def test_every_skill_file_skill_md_names_is_in_the_zip(built_zip):
    """In claude.ai Claude has only the zip: a file SKILL.md sends it to must be there."""
    _, names = built_zip
    named = SKILL_FILE_PATH.findall(SKILL.read_text(encoding="utf-8"))
    assert named
    assert [path for path in named if f"wwm-planner/{path}" not in names] == []


def test_zip_has_no_compiled_files_or_private_material(built_zip):
    _, names = built_zip
    assert not [n for n in names if "__pycache__" in n or n.endswith(".pyc")]
    assert not [n for n in names if "_private" in n or n.startswith("wwm-planner/tests")]


def test_zip_is_reproducible(built_zip, tmp_path):
    output, _ = built_zip
    with zipfile.ZipFile(output) as archive:
        assert {info.date_time for info in archive.infolist()} == {(1980, 1, 1, 0, 0, 0)}
    again = tmp_path / "again.zip"
    load_build_script().build_skill_zip(again)
    assert again.read_bytes() == output.read_bytes()


def test_bundled_package_runs_from_scripts(built_zip, tmp_path):
    """The copy inside the zip is the one that runs, not the installed package."""
    output, _ = built_zip
    with zipfile.ZipFile(output) as archive:
        archive.extractall(tmp_path)
    scripts = tmp_path / "wwm-planner" / "scripts"
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    located = subprocess.run(
        [sys.executable, "-c", "import wwm_planner; print(wwm_planner.__file__)"],
        cwd=scripts, capture_output=True, text=True, env=environment, check=True)
    assert Path(located.stdout.strip()).is_relative_to(scripts)
    report = subprocess.run([sys.executable, "-m", "wwm_planner", FIXTURE], cwd=scripts,
                            capture_output=True, text=True, encoding="utf-8", env=environment)
    assert report.returncode == 0, report.stderr
    assert "## 1. Jade PvE: today 1 → possible 1 · guaranteed 1" in report.stdout
    check = subprocess.run([sys.executable, "-m", "wwm_planner", "--check"], cwd=scripts,
                           capture_output=True, text=True, encoding="utf-8", env=environment)
    assert check.returncode == 0, check.stderr
    assert check.stdout.startswith("Optimizer ready: wwm-planner ")



def frontmatter(**fields: str) -> str:
    values = {"name": "wwm-planner", "description": "Plan builds.", **fields}
    return "\n".join(f'{key}: "{value}"' for key, value in values.items())


@pytest.mark.parametrize("field, limit", [("name", 64), ("description", 200)])
def test_frontmatter_over_the_claude_ai_limit_stops_the_build(field, limit):
    check = load_build_script().check_frontmatter_limits
    check(frontmatter(**{field: "x" * limit}))
    with pytest.raises(ValueError, match=f"'{field}' has {limit + 1} characters.*shorten it by 1"):
        check(frontmatter(**{field: "x" * (limit + 1)}))


def test_frontmatter_without_a_description_stops_the_build():
    with pytest.raises(ValueError, match="no 'description'"):
        load_build_script().check_frontmatter_limits('name: "wwm-planner"')
