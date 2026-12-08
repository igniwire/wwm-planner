"""Write the blank template from code (wwm_planner.adapters.xlsx_template).

Usage: python tools/build_template.py [output.xlsx]   (default template/wwm-builds-sheet.xlsx)

Clean the result before committing it: python3 -I tools/clean_xlsx.py in.xlsx out.xlsx <words>.
"""
from __future__ import annotations

import sys
from pathlib import Path

from wwm_planner.adapters.xlsx_template import build_workbook

DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "template" / "wwm-builds-sheet.xlsx"
# The project's published alias (CLAUDE.md, ground rule 5): never a real name.
AUTHOR = "intelliwire"


def main(arguments: list[str]) -> int:
    output = Path(arguments[0]) if arguments else DEFAULT_OUTPUT
    workbook = build_workbook()
    workbook.properties.creator = AUTHOR
    workbook.properties.lastModifiedBy = AUTHOR
    workbook.save(output)
    print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
