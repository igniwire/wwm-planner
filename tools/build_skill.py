"""Build the skill zip that is uploaded to Claude: SKILL.md plus a copy of the optimizer.

Usage: python tools/build_skill.py [output.zip]      (default: dist/wwm-planner.zip)

Zip layout:
    wwm-planner/SKILL.md
    wwm-planner/LICENSE
    wwm-planner/assets/wwm-planner-sheet.xlsx   the blank template Claude fills
    wwm-planner/scripts/wwm_planner/...      run from scripts/: python -m wwm_planner <sheet.xlsx>

The zip is reproducible: entries are sorted and carry a fixed timestamp, so building twice from
the same sources gives the same bytes.
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

SKILL_NAME = "wwm-planner"
REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = REPOSITORY_ROOT / "dist" / f"{SKILL_NAME}.zip"

SKILL_FILE = Path("skill") / SKILL_NAME / "SKILL.md"
LICENSE_FILE = Path("LICENSE")
TEMPLATE_FILE = Path("template") / "wwm-planner-sheet.xlsx"
TEMPLATE_DESTINATION = "assets/wwm-planner-sheet.xlsx"
PACKAGE_DIRECTORY = Path("src") / "wwm_planner"
PACKAGE_DESTINATION = "scripts/wwm_planner"

# claude.ai refuses to upload a skill whose frontmatter goes over these lengths
# (support.claude.com, "How to create custom skills").
NAME_MAX_LENGTH = 64
DESCRIPTION_MAX_LENGTH = 200
FRONTMATTER_LIMITS = {"name": NAME_MAX_LENGTH, "description": DESCRIPTION_MAX_LENGTH}

# Earliest date a zip entry can carry; a fixed value keeps the zip reproducible.
FIXED_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
# rw-r--r-- for every file, stored in the high bits of external_attr.
FILE_PERMISSIONS = 0o644 << 16


def check_frontmatter_limits(skill_text: str) -> None:
    """Raise ValueError if a frontmatter field is missing or longer than claude.ai accepts."""
    for field, limit in FRONTMATTER_LIMITS.items():
        match = re.search(rf'^{field}: "?(.*?)"?$', skill_text, re.MULTILINE)
        if match is None:
            raise ValueError(f"SKILL.md has no '{field}' in its frontmatter")
        length = len(match.group(1))
        if length > limit:
            raise ValueError(f"SKILL.md '{field}' has {length} characters; claude.ai accepts "
                             f"{limit} at most: shorten it by {length - limit}")


def zip_entries(repository_root: Path) -> dict[str, Path]:
    """Path inside the zip -> source file, for every file the skill needs."""
    entries = {
        f"{SKILL_NAME}/SKILL.md": repository_root / SKILL_FILE,
        f"{SKILL_NAME}/LICENSE": repository_root / LICENSE_FILE,
        f"{SKILL_NAME}/{TEMPLATE_DESTINATION}": repository_root / TEMPLATE_FILE,
    }
    package = repository_root / PACKAGE_DIRECTORY
    for source in sorted(package.rglob("*.py")):
        relative = source.relative_to(package).as_posix()
        entries[f"{SKILL_NAME}/{PACKAGE_DESTINATION}/{relative}"] = source
    missing = [str(source) for source in entries.values() if not source.is_file()]
    if missing:
        raise FileNotFoundError(f"Cannot build the skill, missing files: {missing}")
    check_frontmatter_limits(entries[f"{SKILL_NAME}/SKILL.md"].read_text(encoding="utf-8"))
    return entries


def build_skill_zip(output: Path, repository_root: Path = REPOSITORY_ROOT) -> list[str]:
    """Write the zip and return the names of its entries."""
    entries = zip_entries(repository_root)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=FIXED_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = FILE_PERMISSIONS
            archive.writestr(info, entries[name].read_bytes())
    return sorted(entries)


def main(arguments: list[str]) -> int:
    if len(arguments) > 1:
        print(__doc__.splitlines()[2], file=sys.stderr)
        return 2
    output = Path(arguments[0]) if arguments else DEFAULT_OUTPUT
    try:
        names = build_skill_zip(output)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Built {output} ({len(names)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
