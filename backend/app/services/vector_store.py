"""Vector store (Chroma) for RAG."""

from __future__ import annotations

import logging
from typing import Any, List

from app.config import settings
from app.services.embedding_service import embed_texts, embed_query

logger = logging.getLogger(__name__)

COLLECTION_NAME = "rag_docs"
CHROMA_PATH = str(settings.DATA_DIR / "chroma")


def _get_collection():
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    client = chromadb.PersistentClient(path=CHROMA_PATH, settings=ChromaSettings(anonymized_telemetry=False))
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def add_documents(
    texts: List[str],
    metadatas: List[dict[str, Any]],
    ids: List[str] | None = None,
) -> None:
    """Add text chunks to the vector store."""
    if not texts:
        return
    try:
        coll = _get_collection()
        embeddings = embed_texts(texts)
        if ids is None:
            import uuid
            ids = [str(uuid.uuid4()) for _ in texts]
        coll.add(embeddings=embeddings, documents=texts, metadatas=metadatas, ids=ids)
    except Exception as e:
        logger.exception("Vector store add failed: %s", e)
        raise


def query(query_text: str, n_results: int = 5) -> List[dict[str, Any]]:
    """Return top-n relevant chunks with metadata."""
    try:
        coll = _get_collection()
        emb = embed_query(query_text)
        res = coll.query(query_embeddings=[emb], n_results=n_results, include=["documents", "metadatas"])
        out = []
        if res["documents"] and res["documents"][0]:
            for doc, meta in zip(res["documents"][0], res["metadatas"][0] or []):
                out.append({"text": doc, "metadata": meta or {}})
        return out
    except Exception as e:
        logger.warning("Vector store query failed: %s", e)
        return []


def list_sources() -> List[dict[str, Any]]:
    """List unique ingested sources with chunk count per source."""
    try:
        coll = _get_collection()
        res = coll.get(include=["metadatas"])
        metadatas = res.get("metadatas") or []
        # Group by (source_url or source_title) and count
        groups: dict[str, dict[str, Any]] = {}
        for meta in metadatas:
            if not meta:
                continue
            url = meta.get("source_url") or meta.get("url") or ""
            title = meta.get("source_title") or meta.get("title", "Untitled")
            run_id = meta.get("workflow_run_id", "")
            artifact_type = meta.get("artifact_type", "")
            key = f"{run_id}:{artifact_type}" if run_id and artifact_type else (url if url else title)
            if not key:
                continue
            if key not in groups:
                groups[key] = {
                    "title": title,
                    "url": url,
                    "type": meta.get("source_type", "web"),
                    "chunk_count": 0,
                }
                if run_id:
                    groups[key]["workflow_run_id"] = run_id
                if artifact_type:
                    groups[key]["artifact_type"] = artifact_type
            groups[key]["chunk_count"] += 1
        return list(groups.values())
    except Exception as e:
        logger.warning("Vector store list_sources failed: %s", e)
        return []


def count_documents() -> int:
    """Return total number of chunks in the collection."""
    try:
        coll = _get_collection()
        return coll.count()
    except Exception:
        return 0
