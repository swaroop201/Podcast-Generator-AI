"""YouTube video analysis node."""

from __future__ import annotations

from typing import Any

from app.graph.state import ResearchState
from app.services.llm_groq import groq_client
from app.services.transcript_service import TranscriptService
from app.tools.youtube_tools import get_video_metadata
from app.utils.parsing import extract_youtube_id


def analyze_video_node(state: ResearchState) -> dict[str, Any]:
    """
    Fetch transcript for YouTube URL, summarize, extract insights.

    Returns updates for video_notes and sources.
    """
    user_input = state.get("user_input", "").strip()
    video_id = extract_youtube_id(user_input)

    if not video_id:
        return {
            "video_notes": "Could not parse YouTube video ID.",
            "sources": [],
            "error": "Invalid YouTube URL.",
            "workflow_mode": "standard",
        }

    transcript_svc = TranscriptService()
    transcript = transcript_svc.fetch_youtube_transcript(video_id)
    metadata = get_video_metadata(video_id)
    sources = [metadata]

    if not transcript:
        video_notes = (
            f"No transcript available for video {video_id}. "
            f"Title: {metadata.get('title', 'Unknown')}."
        )
        return {"video_notes": video_notes, "sources": sources, "workflow_mode": "standard"}

    if len(transcript) > 12000:
        chunks = transcript_svc.chunk_for_summarization(transcript)
        summaries = [groq_client.summarize(chunk, max_words=200) for chunk in chunks]
        combined = "\n\n".join(summaries)
    else:
        combined = groq_client.summarize(transcript, max_words=400)

    insights = groq_client.extract_insights(combined)
    video_notes = f"## Summary\n{combined}\n\n## Key Insights\n{insights}"

    return {"video_notes": video_notes, "sources": sources, "workflow_mode": "standard"}
