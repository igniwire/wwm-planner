"""Imports the scripts of tools/, which is not a package."""
import importlib.util
from pathlib import Path
from types import ModuleType

from fixture_paths import HERE

TOOLS = Path(HERE).parent / "tools"


def load_tool(name: str) -> ModuleType:
    """The module of tools/<name>.py."""
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
