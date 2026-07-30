"""
Native (non-MCP) LangChain function tools available to the ticket agent:

- classify_ticket        -> category / priority / needs_engineer classification
- search_closed_tickets   -> RAG lookup over historical resolved tickets
- draft_resolution_from_history -> writes a resolution reply grounded in a past fix

These are plain Python functions decorated with @tool. The ticket-system
*actions* (assign, close, create) live in mcp_client.py instead, since those
are exposed via the MCP server (see mcp_server/ticketing_mcp_server.py).
"""
import json

from langchain_core.tools import tool
from pydantic import BaseModel, Field

import config
from agent.vectorstore import search_similar_tickets


class ClassificationSchema(BaseModel):
    category: str = Field(
        description=(
            "Short category label, e.g. 'Network / VPN', 'Account / Access', "
            "'Hardware', 'Software Installation', 'Performance', 'Billing', "
            "'Email', 'Access Request', 'Software / Compatibility', or 'Other'."
        )
    )
    priority: str = Field(description="One of: low, medium, high, critical.")
    needs_engineer: bool = Field(
        description=(
            "True if this ticket requires hands-on engineering investigation "
            "(e.g. production outage, data integrity, security incident, "
            "unclear root cause, infrastructure change) rather than a "
            "known/documented fix a support agent can apply directly."
        )
    )
    reasoning: str = Field(
        description="One or two sentences explaining the classification."
    )


def _get_classifier_llm():
    llm = config.get_chat_model()
    return llm.with_structured_output(ClassificationSchema)


@tool
def classify_ticket(subject: str, description: str) -> str:
    """
    Classify a support ticket. Returns a JSON string with:
    category, priority (low/medium/high/critical), needs_engineer (bool),
    and reasoning. Always call this FIRST on every new ticket.
    """
    llm = _get_classifier_llm()
    prompt = (
        "Classify the following support ticket.\n\n"
        f"Subject: {subject}\n"
        f"Description: {description}\n\n"
        "Mark needs_engineer=true for anything involving production systems, "
        "data loss/integrity, security, or a root cause that isn't obvious "
        "from a standard runbook. Mark it false for common, well-documented "
        "issues (password resets, standard access requests, known hardware "
        "fixes, typical performance/software issues) that historical "
        "resolutions likely already cover."
    )
    result: ClassificationSchema = llm.invoke(prompt)
    return result.model_dump_json()


@tool
def search_closed_tickets(query: str, k: int = 3) -> str:
    """
    Search historical CLOSED tickets for ones similar to `query` (use the
    ticket's subject + description as the query). Returns a JSON list of
    matches, each with id, subject, category, resolution, and a similarity
    score from 0 to 1 (higher = more similar). Always call this after
    classify_ticket so the agent can ground its answer in precedent.
    """
    matches = search_similar_tickets(query, k=k)
    return json.dumps(matches)


@tool
def draft_resolution_from_history(
    ticket_subject: str, ticket_description: str, similar_tickets_json: str
) -> str:
    """
    Drafts a customer-facing resolution message for a ticket, grounded in the
    provided similar historical tickets (pass the JSON string returned by
    search_closed_tickets). Only call this when you intend to resolve the
    ticket yourself (needs_engineer=false and a good historical match exists).
    Returns the drafted resolution text.
    """
    llm = config.get_chat_model()
    similar = json.loads(similar_tickets_json)
    context = "\n\n".join(
        f"- Past ticket {t['id']} ({t['subject']}): {t['resolution']}"
        for t in similar
    )
    prompt = (
        "Write a clear, friendly resolution message to send to the user who "
        "filed this support ticket, based on how similar past tickets were "
        "resolved. Be specific and actionable (concrete steps), not generic. "
        "Do not mention internal ticket IDs to the user.\n\n"
        f"New ticket subject: {ticket_subject}\n"
        f"New ticket description: {ticket_description}\n\n"
        f"Similar past resolutions:\n{context}\n\n"
        "Resolution message:"
    )
    response = llm.invoke(prompt)
    return response.content if hasattr(response, "content") else str(response)


NATIVE_TOOLS = [classify_ticket, search_closed_tickets, draft_resolution_from_history]
