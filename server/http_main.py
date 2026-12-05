"""MCP Marketplace Search Server — Streamable HTTP Transport."""
import os, sys
os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["PYTHONUTF8"] = "1"
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try: sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
import logging
logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("marketplace-search", instructions="Marketplace search server for finding deals across 9 platforms.", host="127.0.0.1", port=8003)
from server.tools import register_tools
register_tools(mcp)
def main():
    mcp.run(transport="streamable-http")
if __name__ == "__main__":
    main()
