"""Destination knowledge tool: search_destination_guide(query, city=None) -> dict.

Wraps the RAG retriever. Never raises; failures come back as a status dict.
"""
from app.logging_config import get_logger
from app.rag.retriever import RetrievalError, known_cities, search

logger = get_logger(__name__)

DISCLAIMER = (
    "These guides are simplified reference notes, not authoritative or up-to-date "
    "travel or visa advice. Verify official requirements before travelling."
)
MAX_QUERY_LENGTH = 500


def search_destination_guide(query: str, city: str | None = None) -> dict:
    """Search the destination guides. Optionally restrict to one city."""
    request = {"query": query, "city": city}
    try:
        if not isinstance(query, str) or not query.strip():
            return _result("invalid_input", request, message="query must be a non-empty string")
        if len(query) > MAX_QUERY_LENGTH:
            return _result("invalid_input", request, message=f"query is too long (max {MAX_QUERY_LENGTH} characters)")

        cities = known_cities()
        if city is not None and city.strip():
            match = next((c for c in cities if c.lower() == city.strip().lower()), None)
            if match is None:
                return _result(
                    "unknown_destination", request,
                    message=f"'{city}' is not covered by my destination guides.",
                    available_cities=cities,
                )
            city = match
        else:
            city = None

        hits = search(query, city=city)
        if not hits:
            return _result(
                "no_results", request,
                message="No relevant information was found in the destination guides.",
                available_cities=cities,
            )
        chunks = [
            {"text": h.text, "city": h.city, "section": h.section, "source": h.source, "distance": h.distance}
            for h in hits
        ]
        return _result("ok", request, chunks=chunks, disclaimer=DISCLAIMER)
    except RetrievalError as exc:
        return _result("error", request, message=f"The destination knowledge base is unavailable: {exc}")
    except Exception as exc:  # a tool must never crash the agent
        logger.error("destination tool unexpected error", extra={"tool": "search_destination_guide", "error": str(exc)})
        return _result("error", request, message="Unexpected failure while searching the destination guides.")


def _result(status: str, request: dict, **fields) -> dict:
    level = logger.info if status == "ok" else logger.warning
    level("destination tool result", extra={"tool": "search_destination_guide", "tool_args": request, "status": status})
    return {"status": status, **fields}