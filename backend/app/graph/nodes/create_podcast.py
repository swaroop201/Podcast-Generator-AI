"""Podcast creation node."""

from __future__ import annotations

from typing import Any

from app.graph.state import ResearchState
from app.services.podcast_service import PodcastService


def create_podcast_node(state: ResearchState) -> dict[str, Any]:
    """
    Convert report to podcast script, optionally generate audio via TTS.
    """
    report = state.get("report_markdown", "")
    if not report:
        return {"podcast_script": "", "podcast_audio_path": None, "podcast_script_path": None}

    svc = PodcastService()
    run_id = state.get("workflow_run_id", "").strip()
    prefix = f"podcast_{run_id}" if run_id else "podcast"
    script, audio_path, script_path = svc.generate_full(
        report,
        save_script=True,
        filename_prefix=prefix,
    )

    return {
        "podcast_script": script,
        "podcast_audio_path": audio_path,
        "podcast_script_path": script_path,
    }
