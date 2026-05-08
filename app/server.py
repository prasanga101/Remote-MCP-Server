import os
from app.auth.access_control import validate_user
from mcp.server.fastmcp import FastMCP
from app.tools.system_tools import get_system_info, get_cpu_info, get_memory_info, get_disk_info

# ── Auth — runs before anything else ─────────────────────────────
USER_EMAIL = os.getenv("OPSCORE_USER_EMAIL", "").strip()

if not validate_user(USER_EMAIL):
    raise Exception(
        f"OpsCore: access denied for '{USER_EMAIL}'. "
        "Contact your administrator to request access."
    )

# ── MCP Server — only reached if authorized ───────────────────────
mcp = FastMCP("Local System Info API")

@mcp.tool()
def get_system_info_tool():
    """Get full system diagnostics including CPU, memory and disk."""
    return get_system_info()

@mcp.tool()
def get_cpu_info_tool():
    """Get current CPU usage percentage."""
    return get_cpu_info()

@mcp.tool()
def get_memory_info_tool():
    """Get current memory usage and availability."""
    return get_memory_info()

@mcp.tool()
def get_disk_info_tool():
    """Get current disk usage and free space."""
    return get_disk_info()

if __name__ == "__main__":
    mcp.run()