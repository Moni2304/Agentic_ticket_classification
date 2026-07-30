"""
Connects to the ticketing-system MCP server (mcp_server/ticketing_mcp_server.py)
over stdio and loads its tools as LangChain tools, using langchain-mcp-adapters.

The MCP server is spawned as a subprocess per client (stdio transport) --
this is the standard MCP pattern for local tool servers. For a remote/shared
ticketing MCP server you'd swap the "transport": "stdio" config for
"transport": "streamable_http" pointing at its URL; nothing else in this
file or in ticket_agent.py would need to change.
"""
import sys
from functools import lru_cache

from langchain_mcp_adapters.client import MultiServerMCPClient

import config

_mcp_client: MultiServerMCPClient | None = None


def _build_client() -> MultiServerMCPClient:
    return MultiServerMCPClient(
        {
            "ticketing_system": {
                "command": sys.executable,
                "args": [str(config.MCP_SERVER_PATH)],
                "transport": "stdio",
            }
        }
    )


async def get_mcp_tools():
    """
    Returns the list of LangChain-compatible tools exposed by the ticketing
    MCP server: create_ticket, get_ticket, assign_to_engineer, close_ticket,
    list_tickets.
    """
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = _build_client()
    return await _mcp_client.get_tools()
