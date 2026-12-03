"""The layers of docs/architecture.md, checked on the imports: the domain knows nothing else, the
game rules know only the domain, and only the adapters read files. Also keeps the score's
dimensions named the same way everywhere they are listed."""
import ast
from dataclasses import fields
from pathlib import Path

import pytest
from fixture_paths import HERE

from wwm_planner.reporting import DIMENSION_NAMES
from wwm_planner.self_check import sample_inventory
from wwm_planner.solving.alternatives import DIMENSIONS, AlternativeScore
from wwm_planner.solving.milp_solver import _Model
from wwm_planner.solving.solver import SelectionRequest

PACKAGE = Path(HERE).parent / "src" / "wwm_planner"
# Package (folder or module) -> the project packages and third-party libraries it may import.
ALLOWED_IMPORTS = {
    "domain": {"domain"},
    "retuning": {"domain", "retuning"},
    "solving": {"domain", "retuning", "solving", "numpy", "scipy"},
    "verification": {"domain", "solving"},
    "reporting": {"domain", "solving", "verification"},
    "adapters": {"domain", "adapters", "openpyxl"},
}
THIRD_PARTY = {"numpy", "scipy", "openpyxl", "pytest", "pytest_bdd"}


def imported_names(path: Path) -> set[str]:
    """The project package or third-party library behind every import of the module."""
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        modules = ([alias.name for alias in node.names] if isinstance(node, ast.Import)
                   else [node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
        for module in modules:
            parts = module.split(".")
            if parts[0] == "wwm_planner" and len(parts) > 1:
                names.add(parts[1])
            elif parts[0] in THIRD_PARTY:
                names.add(parts[0])
    return names


def modules_of(layer: str) -> list[Path]:
    folder = PACKAGE / layer
    return sorted(folder.glob("*.py")) if folder.is_dir() else [PACKAGE / f"{layer}.py"]


@pytest.mark.parametrize("layer", ALLOWED_IMPORTS)
def test_each_layer_imports_only_what_the_architecture_allows(layer):
    modules = modules_of(layer)
    assert modules
    breaking = {path.name: sorted(imported_names(path) - ALLOWED_IMPORTS[layer]) for path in modules}
    assert {name: imports for name, imports in breaking.items() if imports} == {}


def test_every_dimension_of_the_score_is_listed_named_and_solved():
    """A dimension added to the score but left out of one list would be ignored there without a
    word (the report would not show it, or the solver would not search it)."""
    assert DIMENSIONS == tuple(field.name for field in fields(AlternativeScore))
    assert set(DIMENSION_NAMES) == set(DIMENSIONS)
    inventory = sample_inventory()
    model = _Model(SelectionRequest(inventory.profiles[0], inventory.pieces))
    assert set(model.dimensions) == set(DIMENSIONS)
