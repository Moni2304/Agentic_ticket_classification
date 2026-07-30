import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import config
from agent.ticket_agent import process_ticket
from models.schemas import NewTicketRequest, TicketResult

app = FastAPI(title="Ticket Triage Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.FRONTEND_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _read_tickets_db() -> list[dict]:
    if not config.TICKETS_DB_PATH.exists():
        return []
    with open(config.TICKETS_DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f).get("tickets", [])


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/tickets", response_model=TicketResult)
async def submit_ticket(payload: NewTicketRequest):
    try:
        result = await process_ticket(
            subject=payload.subject,
            description=payload.description,
            submitted_by=payload.submitted_by or "anonymous",
        )
    except Exception as exc:  # surfaced to the UI as a 500 with detail
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return result


@app.get("/api/tickets")
def list_all_tickets():
    return _read_tickets_db()


@app.get("/api/tickets/engineer-queue")
def engineer_queue():
    tickets = _read_tickets_db()
    return [t for t in tickets if t.get("status") == "routed_to_engineer"]


@app.get("/api/tickets/resolved")
def resolved_tickets():
    tickets = _read_tickets_db()
    return [t for t in tickets if t.get("status") == "resolved"]


@app.get("/api/tickets/history")
def closed_ticket_history():
    """Returns the seed historical corpus the agent retrieves from (for the UI's 'Knowledge Base' tab)."""
    with open(config.CLOSED_TICKETS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)
