"""Unit tests for the destination tool."""
import pytest

from app.config import Settings, get_settings
from app.rag import ingestion, retriever
from app.tools import destination_tool as dt


@pytest.fixture(autouse=True)
def temp_vectorstore(tmp_path, monkeypatch):
    base = get_settings()
    patched = Settings(
        google_api_key="test", gemini_model=base.gemini_model, embedding_model=base.embedding_model,
        log_level="INFO", weather_timeout=5, data_dir=base.data_dir,
        vectorstore_dir=tmp_path / "vs", logs_dir=tmp_path / "logs",
    )
    monkeypatch.setattr(retriever, "get_settings", lambda: patched)
    monkeypatch.setattr(ingestion, "get_settings", lambda: patched)


def test_ok_with_sources():
    r = dt.search_destination_guide("what to pack for cold wet weather", city="Reykjavik")
    assert r["status"] == "ok"
    assert r["chunks"][0]["section"] == "Packing Tips"
    assert r["chunks"][0]["source"] == "reykjavik.txt"
    assert "not authoritative" in r["disclaimer"]


def test_city_match_is_case_insensitive():
    assert dt.search_destination_guide("best time to visit", city="tokyo")["status"] == "ok"


def test_unknown_destination_lists_available_cities():
    r = dt.search_destination_guide("visa rules", city="Paris")
    assert r["status"] == "unknown_destination"
    assert r["available_cities"] == ["Bangkok", "Barcelona", "Reykjavik", "Tokyo"]


def test_no_results_for_irrelevant_query():
    assert dt.search_destination_guide("how do I bake a chocolate cake")["status"] == "no_results"


def test_invalid_input():
    assert dt.search_destination_guide("")["status"] == "invalid_input"
    assert dt.search_destination_guide("x" * 600)["status"] == "invalid_input"


def test_retrieval_failure_becomes_error_status(monkeypatch):
    def boom(*a, **k):
        raise retriever.RetrievalError("db down")
    monkeypatch.setattr(dt, "search", boom)
    r = dt.search_destination_guide("packing", city="Tokyo")
    assert r["status"] == "error" and "unavailable" in r["message"]