"""Lightweight embedding service using sentence-transformers (local, free)."""

from __future__ import annotations

import logging
from typing import List

logger = logging.getLogger(__name__)

_model = None


def get_embedding_model():
    """Lazy-load the sentence-transformers model."""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception as e:
            logger.warning("sentence-transformers not available: %s", e)
            raise
    return _model


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed a list of texts; returns list of vectors."""
    model = get_embedding_model()
    return model.encode(texts, convert_to_numpy=True).tolist()


def embed_query(query: str) -> List[float]:
    """Embed a single query string."""
    return embed_texts([query])[0]
