"""
Builds and queries a Chroma vector store over the historical closed-ticket
corpus (backend/data/closed_tickets.json). This is the retrieval half of the
RAG flow the agent uses to answer tickets from precedent.
"""
import json
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

import config


def _load_closed_tickets() -> list[dict]:
    with open(config.CLOSED_TICKETS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _tickets_to_documents(tickets: list[dict]) -> list[Document]:
    docs = []
    for t in tickets:
        # Embed subject + description so retrieval matches on the *problem*,
        # metadata carries the resolution so we don't need a second lookup.
        content = f"{t['subject']}\n{t['description']}"
        docs.append(
            Document(
                page_content=content,
                metadata={
                    "id": t["id"],
                    "subject": t["subject"],
                    "category": t["category"],
                    "resolution": t["resolution"],
                    "tags": ", ".join(t.get("tags", [])),
                },
            )
        )
    return docs


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    """
    Returns a persisted Chroma vector store, building it on first call.
    Cached for the lifetime of the process.
    """
    embeddings = OpenAIEmbeddings(model=config.EMBEDDING_MODEL)
    persist_dir = str(config.CHROMA_PERSIST_DIR)

    store = Chroma(
        collection_name="closed_tickets",
        embedding_function=embeddings,
        persist_directory=persist_dir,
    )

    # If the collection is empty (first run), populate it from the seed data.
    if store._collection.count() == 0:
        tickets = _load_closed_tickets()
        docs = _tickets_to_documents(tickets)
        ids = [t["id"] for t in tickets]
        store.add_documents(docs, ids=ids)

    return store


def search_similar_tickets(query: str, k: int = 3) -> list[dict]:
    """
    Returns the top-k historical closed tickets most similar to `query`,
    each with a normalized similarity score in [0, 1] (higher = more similar).
    """
    store = get_vectorstore()
    results = store.similarity_search_with_relevance_scores(query, k=k)

    matches = []
    for doc, score in results:
        matches.append(
            {
                "id": doc.metadata["id"],
                "subject": doc.metadata["subject"],
                "category": doc.metadata["category"],
                "resolution": doc.metadata["resolution"],
                "score": round(max(0.0, min(1.0, score)), 4),
            }
        )
    return matches
