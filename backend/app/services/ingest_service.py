"""Ingest URLs/topics into the RAG vector store."""

from __future__ import annotations

import hashlib
import logging
import re
import uuid
from typing import List, Tuple

from app.services.transcript_service import TranscriptService
from app.services.web_search_service import WebSearchService
from app.services.vector_store import add_documents
from app.tools.web_tools import fetch_page_text
from app.utils.parsing import extract_youtube_id, is_youtube_url, is_web_url

logger = logging.getLogger(__name__)

CHUNK_SIZE = 600
CHUNK_OVERLAP = 100


def _chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """Split text into overlapping chunks."""
    text = text.strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - overlap
    return chunks


def _extract_text_from_input(user_input: str) -> Tuple[str, str, str]:
    """
    Fetch content for a URL or topic. Returns (full_text, title, source_type).
    """
    user_input = user_input.strip()
    if is_youtube_url(user_input):
        video_id = extract_youtube_id(user_input)
        if not video_id:
            return "", "", "youtube"
        ts = TranscriptService()
        text = ts.fetch_youtube_transcript(video_id)
        title = f"YouTube video {video_id}"
        return text, title, "youtube"
    if is_web_url(user_input):
        text, title = fetch_page_text(user_input, max_chars=30000)
        return text, title or user_input, "web"
    # Topic: search and fetch first result
    search_svc = WebSearchService()
    results = search_svc.search(user_input, num_results=3)
    parts = []
    title = user_input
    for r in results:
        url = r.get("url", "")
        if not url:
            continue
        t, _ = fetch_page_text(url, max_chars=8000)
        if t and not t.startswith("[Error"):
            parts.append(t)
            if not title or title == user_input:
                title = r.get("title", url)
    return "\n\n".join(parts), title, "topic"


def ingest(input_str: str) -> dict:
    """
    Ingest a URL or topic into the vector store.
    Returns {"ok": True, "chunks_added": N, "title": str, "source_type": str} or {"ok": False, "error": str}.
    """
    try:
        text, title, source_type = _extract_text_from_input(input_str)
        if not text or len(text) < 50:
            return {"ok": False, "error": "Could not extract enough text from the input."}
        chunks = _chunk_text(text)
        if not chunks:
            return {"ok": False, "error": "No chunks produced."}
        source_url = input_str if (is_youtube_url(input_str) or is_web_url(input_str)) else ""
        metadatas = [
            {
                "source_url": source_url,
                "source_title": title,
                "source_type": source_type,
            }
            for _ in chunks
        ]
        ids = [f"{hashlib.md5((source_url + title).encode()).hexdigest()}_{i}" for i in range(len(chunks))]
        add_documents(texts=chunks, metadatas=metadatas, ids=ids)
        return {
            "ok": True,
            "chunks_added": len(chunks),
            "title": title,
            "source_type": source_type,
            "source_url": source_url or None,
        }
    except Exception as e:
        logger.exception("Ingest failed: %s", e)
        return {"ok": False, "error": str(e)}
