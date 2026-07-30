from typing import Literal, Optional

from pydantic import BaseModel, Field


class NewTicketRequest(BaseModel):
    subject: str = Field(..., description="Short ticket title")
    description: str = Field(..., description="Full ticket description from the user")
    submitted_by: Optional[str] = Field(
        default="anonymous", description="Name or email of the requester"
    )


class SimilarTicket(BaseModel):
    id: str
    subject: str
    resolution: str
    score: float


class TicketResult(BaseModel):
    ticket_id: str
    subject: str
    description: str
    category: str
    priority: Literal["low", "medium", "high", "critical"]
    needs_engineer: bool
    status: Literal["resolved", "routed_to_engineer"]
    resolution: Optional[str] = None
    routing_reason: Optional[str] = None
    similar_tickets: list[SimilarTicket] = []
    agent_trace: list[str] = Field(
        default_factory=list,
        description="Human-readable log of the agent's tool calls, for UI transparency",
    )
