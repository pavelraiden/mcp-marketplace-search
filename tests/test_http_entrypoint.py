"""The live MCP service (systemd unit on the AI Core server) runs server/http_main.py.

These checks read the file's syntax tree, so they need no MCP package installed: they pin the
transport and the address nginx proxies /marketplace-search/ to (127.0.0.1:8003).
"""

import ast
from pathlib import Path

ENTRY = Path(__file__).resolve().parent.parent / "server" / "http_main.py"


def _calls(tree, name):
    return [n for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and (getattr(n.func, "id", None) == name or getattr(n.func, "attr", None) == name)]


def _kwargs(call):
    return {k.arg: k.value.value for k in call.keywords if isinstance(k.value, ast.Constant)}


def test_http_entrypoint_exists():
    assert ENTRY.is_file(), "server/http_main.py (the entry point the live service runs) is missing"


def test_http_entrypoint_binds_loopback_8003():
    tree = ast.parse(ENTRY.read_text(encoding="utf-8"))
    servers = _calls(tree, "FastMCP")
    assert servers, "no FastMCP(...) server is created"
    kw = _kwargs(servers[0])
    assert kw.get("host") == "127.0.0.1"
    assert kw.get("port") == 8003


def test_http_entrypoint_runs_streamable_http():
    tree = ast.parse(ENTRY.read_text(encoding="utf-8"))
    runs = [c for c in _calls(tree, "run") if _kwargs(c).get("transport") == "streamable-http"]
    assert runs, "mcp.run(transport='streamable-http') not found"
