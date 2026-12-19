"""Sentence Transformers embedding function, loaded once and reused."""
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.config import get_settings
from app.logging_config import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_model() -> SentenceTransformer:
    name = get_settings().embedding_model
    logger.info("loading embedding model", extra={"model": name})
    return SentenceTransformer(name)


def embed_texts(texts: list[str]) -> list[list[float]]:
    vectors = get_model().encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return vectors.tolist()