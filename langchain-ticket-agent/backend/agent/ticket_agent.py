"""
The ticket triage agent: a LangChain tool-calling agent with access to both
native function tools (classification, RAG retrieval, drafting) and MCP tools
(the ticketing system's create/assign/close operations).

Flow enforced by the system prompt:
  1. classify_ticket(subject, description)
  2. search_closed_tickets(query) using the ticket's own text
  3. If needs_engineer is false AND the best match's score is above the
     auto-resolve threshold -> draft_resolution_from_history(...), then call
     the MCP tool close_ticket(...)
  4. Otherwise -> call the MCP tool assign_to_engineer(...) with a clear
     reason (and reference the closest historical ticket, if any, so the
     engineer has context even when it wasn't a confident enough match to
     auto-resolve)

A ticket row is created up front via the MCP create_ticket tool so the
ticketing "database" (backend/data/tickets_db.json) always has a consistent
record, and the final state is read back from there after the agent runs.
"""
import json

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

import config
from agent.mcp_client import get_mcp_tools
from agent.tools import NATIVE_TOOLS

SYSTEM_PROMPT = """You are the triage agent for an IT support ticketing system.

For every new ticket you MUST, in order:
1. Call classify_ticket to get category, priority, and needs_engineer.
2. Call search_closed_tickets using the ticket subject + description as the
   query, to find similar historical resolutions.
3. Decide:
   - If needs_engineer is false AND the top match has score >= {threshold},
     call draft_resolution_from_history to write the resolution, then call
     the close_ticket tool (ticket_id={ticket_id}, plus the category/priority
     from step 1 and the resolution text) to close the ticket.
   - Otherwise, call the assign_to_engineer tool (ticket_id={ticket_id}, plus
     category/priority from step 1, and a specific `reason` string explaining
     why this needs a human -- mention the closest historical ticket if one
     exists but wasn't a confident enough match).
4. After calling close_ticket or assign_to_engineer, reply with a short
   one-sentence confirmation of what you did. Do not skip steps or call
   close_ticket and assign_to_engineer both.

The ticket_id for this ticket is: {ticket_id}
"""


async def _build_agent_executor(ticket_id: str, threshold: float) -> AgentExecutor:
    mcp_tools = await get_mcp_tools()
    all_tools = NATIVE_TOOLS + mcp_tools

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT.format(ticket_id=ticket_id, threshold=threshold)),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )

    llm = config.get_chat_model()
    agent = create_tool_calling_agent(llm, all_tools, prompt)
    return AgentExecutor(
        agent=agent,
        tools=all_tools,
        verbose=False,
        return_intermediate_steps=True,
        max_iterations=8,
    )


def _find_tool_result(intermediate_steps, tool_name: str):
    """Returns the observation (string) from the most recent call to `tool_name`, if any."""
    for action, observation in reversed(intermediate_steps):
        if getattr(action, "tool", None) == tool_name:
            return observation
    return None


def _trace_from_steps(intermediate_steps) -> list[str]:
    trace = []
    for action, observation in intermediate_steps:
        tool = getattr(action, "tool", "?")
        trace.append(f"called `{tool}`")
    return trace


async def process_ticket(subject: str, description: str, submitted_by: str) -> dict:
    """
    Runs the full triage flow for a new ticket and returns a dict shaped like
    models.schemas.TicketResult.
    """
    mcp_tools = await get_mcp_tools()
    create_tool = next(t for t in mcp_tools if t.name == "create_ticket")
    get_tool = next(t for t in mcp_tools if t.name == "get_ticket")

    created_raw = await create_tool.ainvoke(
        {"subject": subject, "description": description, "submitted_by": submitted_by}
    )
    created = json.loads(created_raw)
    ticket_id = created["ticket_id"]

    executor = await _build_agent_executor(ticket_id, config.AUTO_RESOLVE_SIMILARITY_THRESHOLD)

    agent_input = (
        f"New ticket received.\nSubject: {subject}\nDescription: {description}\n"
        f"ticket_id: {ticket_id}"
    )
    result = await executor.ainvoke({"input": agent_input})

    steps = result.get("intermediate_steps", [])
    trace = _trace_from_steps(steps)

    similar_raw = _find_tool_result(steps, "search_closed_tickets")
    similar_tickets = json.loads(similar_raw) if similar_raw else []

    # Read back the authoritative final state from the ticketing system.
    final_raw = await get_tool.ainvoke({"ticket_id": ticket_id})
    final = json.loads(final_raw)

    # Safety net: if the agent didn't close the loop (e.g. hit max_iterations
    # without calling close_ticket/assign_to_engineer), fail safe by routing
    # to an engineer rather than silently leaving the ticket "open".
    if final.get("status") == "open":
        assign_tool = next(t for t in mcp_tools if t.name == "assign_to_engineer")
        assign_raw = await assign_tool.ainvoke(
            {
                "ticket_id": ticket_id,
                "category": "Uncategorized",
                "priority": "medium",
                "reason": (
                    "Auto-routed: the triage agent did not reach a confident "
                    "resolve/route decision within its step budget."
                ),
            }
        )
        final = json.loads(assign_raw)

    return {
        "ticket_id": ticket_id,
        "subject": subject,
        "description": description,
        "category": final.get("category") or "Uncategorized",
        "priority": final.get("priority") or "medium",
        "needs_engineer": final.get("status") == "routed_to_engineer",
        "status": final.get("status", "open"),
        "resolution": final.get("resolution"),
        "routing_reason": final.get("routing_reason"),
        "similar_tickets": similar_tickets,
        "agent_trace": trace,
    }
