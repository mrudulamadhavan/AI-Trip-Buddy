"""Let the tests import src/trip_mcp_server.py even when `mcp`/`pydantic` aren't installed."""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

try:
    import mcp.server.fastmcp  # noqa: F401
    import pydantic  # noqa: F401
except ImportError:
    class FastMCP:
        def __init__(self, *a, **k): ...
        def tool(self, *a, **k): return lambda f: f
        def resource(self, *a, **k): return lambda f: f
        def prompt(self, *a, **k): return lambda f: f

    mods = {n: types.ModuleType(n) for n in ("mcp", "mcp.server", "mcp.server.fastmcp", "pydantic")}
    mods["mcp.server.fastmcp"].FastMCP = FastMCP
    mods["pydantic"].Field = lambda *a, **k: None
    sys.modules.update(mods)
