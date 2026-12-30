"""The version a sheet carries (Summary A2). Updating the skill does not update the player's sheet:
the report says so when the template changed after the sheet was made. A notice, never a stop."""
from __future__ import annotations

import re
from typing import Any

from wwm_planner import __version__

SHEET_VERSION_CELL = (2, 1)     # Summary A2 (row, column)
SHEET_VERSION_LABEL = "Sheet version: "
# The first version that writes its number in the sheet.
FIRST_VERSION_WRITTEN = "0.1.4"
# The last version whose template is not the one before it. tests/test_template_generator.py fails
# when the template changes and this does not.
TEMPLATE_CHANGED_IN = "0.1.6"

Version = tuple[int, ...]


def version_label() -> str:
    """What the template and a resized sheet have in Summary A2."""
    return f"{SHEET_VERSION_LABEL}{__version__}"


def read_version(cell_value: Any) -> Version | None:
    """The version in a Summary A2 value, or None when it holds none."""
    match = re.fullmatch(re.escape(SHEET_VERSION_LABEL) + r"(\d+(?:\.\d+)*)",
                         str(cell_value or "").strip())
    return _numbers(match.group(1)) if match else None


def version_notice(cell_value: Any, changed_in: str = TEMPLATE_CHANGED_IN) -> str | None:
    """The line the report starts with when the template changed after the sheet was made."""
    version = read_version(cell_value)
    if version is None:
        return (f"Sheet with no version (made before {FIRST_VERSION_WRITTEN}): rebuild it with "
                f"--resize to get the template's changes")
    if version >= _numbers(changed_in):
        return None
    return (f"Sheet version {'.'.join(map(str, version))}; the template changed in {changed_in}: "
            f"rebuild it with --resize to get the changes")


def version_status(cell_value: Any, changed_in: str = TEMPLATE_CHANGED_IN) -> str:
    """The skill's version and the sheet's, and whether the sheet needs an update."""
    skill = f"Skill version {__version__}"
    notice = version_notice(cell_value, changed_in)
    if notice:
        return f"{skill}\nUpdate the sheet. {notice}"
    sheet = ".".join(map(str, read_version(cell_value) or ()))
    return f"{skill}\nSheet version {sheet}: up to date (the template last changed in {changed_in})"


def _numbers(version: str) -> Version:
    return tuple(int(number) for number in version.split("."))
