"""Run the compiled LangGraph workflow and collect step-by-step trace for the UI."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def _summarize_node_update(node: str, update: Any) -> str:
    if not isinstance(update, dict):
        return ""
    if node == "search_research":
        n = len(update.get("sources") or [])
        notes = update.get("research_notes") or ""
        return f"{n} source(s); research notes ~{len(notes)} chars"
    if node == "analyze_video":
        if update.get("error"):
            return f"Video branch: {update.get('error')}"
        n = len(update.get("sources") or [])
        notes = update.get("video_notes") or ""
        return f"{n} source(s); video notes ~{len(notes)} chars"
    if node == "create_report":
        r = update.get("report_markdown") or ""
        return f"Report ~{len(r)} chars"
    if node == "create_podcast":
        audio = update.get("podcast_audio_path")
        script = update.get("podcast_script") or ""
        if audio:
            return f"Script ~{len(script)} chars; audio generated"
        return f"Script ~{len(script)} chars; no audio (TTS off or failed)"
    return ""


def run_workflow_with_trace(workflow: Any, initial_state: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """
    Single execution: stream updates + values to build trace and final state.

    Returns (final_state, trace_steps) where each step is {"node", "detail"}.
    """
    trace: list[dict[str, str]] = []
    final_state: dict[str, Any] | None = None

    try:
        stream_iter = workflow.stream(initial_state, stream_mode=["updates", "values"])
        for item in stream_iter:
            if isinstance(item, tuple) and len(item) == 2:
                mode, payload = item
                if mode == "updates" and isinstance(payload, dict):
                    for node_name, upd in payload.items():
                        detail = _summarize_node_update(node_name, upd)
                        trace.append({"node": node_name, "detail": detail})
                elif mode == "values" and isinstance(payload, dict):
                    final_state = payload
            elif isinstance(item, dict):
                # Some versions yield plain update dicts when a single stream mode is used
                for node_name, upd in item.items():
                    detail = _summarize_node_update(node_name, upd)
                    trace.append({"node": node_name, "detail": detail})
    except Exception as e:
        logger.warning("Workflow stream failed, falling back to invoke: %s", e)
        final_state = None

    if final_state is None:
        final_state = workflow.invoke(initial_state)

    return final_state, trace
