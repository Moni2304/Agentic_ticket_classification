"""
Ticketing System MCP Server
============================

Exposes the ticketing system's write/read operations as MCP tools over
stdio, using the official `mcp` Python SDK's FastMCP helper. In a real
deployment this file would call out to Jira/Zendesk/ServiceNow APIs instead
of a JSON file -- the tool signatures (and therefore the agent code that
calls them) would not need to change.

Run standalone for debugging:
    python mcp_server/ticketing_mcp_server.py

Normally this is launched as a subprocess by agent/mcp_client.py via
MultiServerMCPClient (stdio transport), not run directly.
"""
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "tickets_db.json"

mcp = FastMCP("ticketing-system")


def _read_db() -> dict:
    if not DB_PATH.exists():
        return {"tickets": []}
    with open(DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_db(db: dict) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@mcp.tool()
def create_ticket(subject: str, description: str, submitted_by: str = "anonymous") -> str:
    """
    Create a new ticket in the ticketing system with status 'open'.
    Returns the JSON of the created ticket, including its generated ticket_id.
    """
    db = _read_db()
    ticket_id = f"TCK-{uuid.uuid4().hex[:8].upper()}"
    ticket = {
        "ticket_id": ticket_id,
        "subject": subject,
        "description": description,
        "submitted_by": submitted_by,
        "status": "open",
        "category": None,
        "priority": None,
        "resolution": None,
        "routing_reason": None,
        "created_at": _now(),
        "updated_at": _now(),
    }
    db.setdefault("tickets", []).append(ticket)
    _write_db(db)
    return json.dumps(ticket)


@mcp.tool()
def get_ticket(ticket_id: str) -> str:
    """Fetch a single ticket by its ticket_id. Returns JSON, or an error object if not found."""
    db = _read_db()
    for t in db.get("tickets", []):
        if t["ticket_id"] == ticket_id:
            return json.dumps(t)
    return json.dumps({"error": f"ticket {ticket_id} not found"})


@mcp.tool()
def assign_to_engineer(ticket_id: str, category: str, priority: str, reason: str) -> str:
    """
    Route a ticket to the human engineering queue because it needs hands-on
    investigation. Sets status='routed_to_engineer' and records the reason
    (and closest historical context, if any) so the engineer has a head start.
    Returns the updated ticket JSON.
    """
    db = _read_db()
    for t in db.get("tickets", []):
        if t["ticket_id"] == ticket_id:
            t["status"] = "routed_to_engineer"
            t["category"] = category
            t["priority"] = priority
            t["routing_reason"] = reason
            t["updated_at"] = _now()
            _write_db(db)
            return json.dumps(t)
    return json.dumps({"error": f"ticket {ticket_id} not found"})


@mcp.tool()
def close_ticket(ticket_id: str, category: str, priority: str, resolution: str) -> str:
    """
    Close a ticket with a resolution the agent generated from historical
    precedent. Sets status='resolved'. Returns the updated ticket JSON.
    """
    db = _read_db()
    for t in db.get("tickets", []):
        if t["ticket_id"] == ticket_id:
            t["status"] = "resolved"
            t["category"] = category
            t["priority"] = priority
            t["resolution"] = resolution
            t["updated_at"] = _now()
            _write_db(db)
            return json.dumps(t)
    return json.dumps({"error": f"ticket {ticket_id} not found"})


@mcp.tool()
def list_tickets(status: str = "all") -> str:
    """
    List tickets, optionally filtered by status
    ('open', 'resolved', 'routed_to_engineer', or 'all'). Returns a JSON list.
    """
    db = _read_db()
    tickets = db.get("tickets", [])
    if status != "all":
        tickets = [t for t in tickets if t["status"] == status]
    return json.dumps(tickets)


if __name__ == "__main__":
    # stdio transport: this process communicates over stdin/stdout with the
    # MCP client that spawns it (see agent/mcp_client.py).
    mcp.run(transport="stdio")
    sys.exit(0)
