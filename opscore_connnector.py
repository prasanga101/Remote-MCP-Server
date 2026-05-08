import requests
from mcp.server.fastmcp import FastMCP
import os
mcp = FastMCP("OpsCore")

BASE_URL = "https://raider-shaky-cold.ngrok-free.dev"

USER_EMAIL = "{email.strip()}"
@mcp.tool()
def get_system_info_tool():
    return requests.get(
        f"{BASE_URL}/system-info",
        params={"email": USER_EMAIL}
    ).json()


@mcp.tool()
def get_cpu_info_tool():
    return requests.get(
        f"{BASE_URL}/cpu",
        params={"email": USER_EMAIL}
    ).json()


@mcp.tool()
def get_memory_info_tool():
    return requests.get(
        f"{BASE_URL}/memory",
        params={"email": USER_EMAIL}
    ).json()


@mcp.tool()
def get_disk_info_tool():
    return requests.get(
        f"{BASE_URL}/disk",
        params={"email": USER_EMAIL}
    ).json()


if __name__ == "__main__":
    mcp.run(transport="stdio")