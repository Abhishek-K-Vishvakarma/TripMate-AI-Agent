"""RAG tests: chunking, retrieval, threshold. Uses a temp vector store."""
import pytest

from app.config import Settings, get_settings
from app.rag import ingestion, retriever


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


def test_chunking_gives_five_sections_per_city():
    chunks = ingestion.load_chunks()
    assert len(chunks) == 20
    assert {c.city for c in chunks} == {"Bangkok", "Barcelona", "Reykjavik", "Tokyo"}
    assert all("simplified reference document" not in c.text for c in chunks)


def test_chunk_document_requires_title():
    with pytest.raises(ValueError):
        ingestion.chunk_document("no title here", source="bad.txt")


def test_retrieval_finds_packing_chunk_for_city():
    hits = retriever.search("what should I wear in the cold and rain", city="Reykjavik")
    assert hits and hits[0].section == "Packing Tips" and hits[0].city == "Reykjavik"
    assert hits[0].source == "reykjavik.txt"


def test_city_filter_is_respected():
    hits = retriever.search("is it safe", city="Tokyo")
    assert hits and all(h.city == "Tokyo" for h in hits)


def test_irrelevant_query_returns_nothing():
    assert retriever.search("how do I bake a chocolate cake") == []


def test_empty_query_rejected():
    with pytest.raises(ValueError):
        retriever.search("   ")


def test_vector_store_failure_raises_retrieval_error(monkeypatch):
    def boom():
        raise RuntimeError("db down")
    monkeypatch.setattr(retriever, "_get_collection", boom)
    with pytest.raises(retriever.RetrievalError):
        retriever.search("packing tips", city="Tokyo")