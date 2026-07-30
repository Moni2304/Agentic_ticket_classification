"""
Central configuration for the ticket-triage backend.

All values are read from environment variables (see ../.env.example).
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CLOSED_TICKETS_PATH = DATA_DIR / "closed_tickets.json"
TICKETS_DB_PATH = DATA_DIR / "tickets_db.json"
CHROMA_PERSIST_DIR = DATA_DIR / "chroma_index"
MCP_SERVER_PATH = BASE_DIR / "mcp_server" / "ticketing_mcp_server.py"

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai").lower()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

AUTO_RESOLVE_SIMILARITY_THRESHOLD = float(
    os.getenv("AUTO_RESOLVE_SIMILARITY_THRESHOLD", "0.78")
)

FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")


def get_chat_model():
    """Builds the LangChain chat model according to LLM_PROVIDER."""
    if LLM_PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic

        if not ANTHROPIC_API_KEY:
            raise RuntimeError(
                "LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is not set."
            )
        return ChatAnthropic(model=ANTHROPIC_MODEL, temperature=0)

    from langchain_openai import ChatOpenAI

    if not OPENAI_API_KEY:
        raise RuntimeError("LLM_PROVIDER=openai but OPENAI_API_KEY is not set.")
    return ChatOpenAI(model=OPENAI_MODEL, temperature=0)
