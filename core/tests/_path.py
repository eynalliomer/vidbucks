"""Puts core/tools on the import path for the tests."""
import pathlib, sys
TOOLS = pathlib.Path(__file__).resolve().parent.parent / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
