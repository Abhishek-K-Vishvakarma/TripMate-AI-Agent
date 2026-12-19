"""ChromaDB indexing and semantic retrieval over destination guides."""
from dataclasses import dataclass

import chromadb

from app.config import get_settings
from app.logging_config import get_logger
from app.rag.embeddings import embed_texts
from app.rag.ingestion import load_chunks

logger = get_logger(__name__)

# Cosine distance: 0 = identical, higher = less similar. Calibrated in tests measured: off-topic ~0.89+, short travel queries 0.60-0.76.
MAX_DISTANCE = 0.80
DEFAULT_TOP_K = 3


class RetrievalError(Exception):
    """Raised when the vector store cannot be reached or queried."""


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    city: str
    section: str
    source: str
    distance: float


def _get_collection():
    settings = get_settings()
    settings.vectorstore_dir.mkdir(exist_ok=True)
    client = chromadb.PersistentClient(path=str(settings.vectorstore_dir))
    return client.get_or_create_collection(
        name=settings.collection_name, metadata={"hnsw:space": "cosine"}
    )


def known_cities() -> list[str]:
    return sorted({c.city for c in load_chunks()})


def build_index(force: bool = False) -> int:
    """Embed all chunks and store them in ChromaDB. Returns number of chunks indexed."""
    try:
        collection = _get_collection()
        chunks = load_chunks()
        if not chunks:
            raise RetrievalError("no destination chunks found; check the data/ folder")
        if collection.count() == len(chunks) and not force:
            logger.info("index already built", extra={"chunks": collection.count()})
            return collection.count()
        existing = collection.get()["ids"]
        if existing:
            collection.delete(ids=existing)
        collection.add(
            ids=[c.id for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=embed_texts([c.text for c in chunks]),
            metadatas=[{"city": c.city, "section": c.section, "source": c.source} for c in chunks],
        )
        logger.info("index built", extra={"chunks": len(chunks)})
        return len(chunks)
    except RetrievalError:
        raise
    except Exception as exc:
        logger.error("index build failed", extra={"error": str(exc)})
        raise RetrievalError(f"could not build the destination index: {exc}") from exc


def search(query: str, city: str | None = None, top_k: int = DEFAULT_TOP_K) -> list[RetrievedChunk]:
    """Return the most relevant chunks. Empty list means nothing relevant was found."""
    if not query or not query.strip():
        raise ValueError("query must be a non-empty string")
    try:
        build_index()
        collection = _get_collection()
        where = {"city": city.strip().title()} if city and city.strip() else None
        result = collection.query(
            query_embeddings=embed_texts([query.strip()]),
            n_results=top_k,
            where=where,
        )
    except Exception as exc:
        logger.error("retrieval failed", extra={"query": query, "error": str(exc)})
        raise RetrievalError(f"destination search is unavailable: {exc}") from exc

    hits = []
    for doc, meta, dist in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
        if dist <= MAX_DISTANCE:
            hits.append(RetrievedChunk(doc, meta["city"], meta["section"], meta["source"], round(dist, 3)))
    logger.info("retrieval done", extra={"query": query, "city": city, "hits": len(hits)})
    return hits