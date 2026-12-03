"""Paths of the sheet fixtures, importable from any test module."""
import glob
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "fixtures", "sample_sheet_rev181.xlsx")
# Real exported sheets (optional): every .xlsx in fixtures/real runs the oracle too.
# The blank English template Claude fills (plantilla/ in the repository).
TEMPLATE = os.path.join(HERE, os.pardir, "plantilla", "wwm-builds-sheet.xlsx")
REAL_SHEETS = sorted(glob.glob(os.path.join(HERE, "fixtures", "real", "*.xlsx")))
