"""Index workflow outputs into RAG with clear per-run metadata."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.services.vector_store import add_documents

CHUNK_SIZE = 700
CHUNK_OVERLAP = 120


def _chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap
    return chunks


def _build_metadatas(
    chunk_count: int,
    *,
    run_id: str,
    artifact_type: str,
    artifact_label: str,
    input_text: str,
    input_type: str,
    file_path: str | None,
) -> list[dict[str, Any]]:
    created_at = datetime.now(timezone.utc).isoformat()
    source_title = f"Workflow {run_id} | {artifact_label}"
    return [
        {
            "workflow_run_id": run_id,
            "artifact_type": artifact_type,
            "source_type": "workflow_artifact",
            "source_url": f"workflow://{run_id}/{artifact_type}",
            "source_title": source_title,
            "workflow_input": input_text[:300],
            "workflow_input_type": input_type,
            "created_at": created_at,
            "artifact_path": file_path or "",
        }
        for _ in range(chunk_count)
    ]


def index_workflow_outputs(
    *,
    run_id: str,
    input_text: str,
    input_type: str,
    report_markdown: str,
    report_path: str | None,
    podcast_script: str,
    podcast_script_path: str | None,
    research_notes: str,
    video_notes: str,
) -> dict[str, int]:
    """
    Persist workflow artifacts into Chroma.

    Returns chunk counts by artifact type.
    """
    if not run_id:
        return {}

    artifacts = [
        ("report_markdown", "Report", report_markdown, report_path),
        ("podcast_script", "Podcast script", podcast_script, podcast_script_path),
        ("research_notes", "Research notes", research_notes, None),
        ("video_notes", "Video notes", video_notes, None),
    ]

    summary: dict[str, int] = {}
    for artifact_type, label, content, file_path in artifacts:
        chunks = _chunk_text(content)
        if not chunks:
            summary[artifact_type] = 0
            continue
        metadatas = _build_metadatas(
            len(chunks),
            run_id=run_id,
            artifact_type=artifact_type,
            artifact_label=label,
            input_text=input_text,
            input_type=input_type,
            file_path=file_path,
        )
        ids = [f"workflow:{run_id}:{artifact_type}:{i}" for i in range(len(chunks))]
        add_documents(chunks, metadatas, ids=ids)
        summary[artifact_type] = len(chunks)
    return summary
