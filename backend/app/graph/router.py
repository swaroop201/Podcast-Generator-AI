from __future__ import annotations

from typing import Literal

from app.graph.state import InputType, ResearchState
from app.utils import parsing


def route_input(state: ResearchState) -> Literal["analyze_video", "search_research"]:
    """
    Determine which branch of the workflow should handle the current input.

    - YouTube URL -> analyze_video
    - Web URL or plain topic -> search_research
    """

    raw_input = state.get("user_input", "") or ""
    cleaned = raw_input.strip()

    if not cleaned:
        state["input_type"] = "unknown"
        state["error"] = "Empty input provided."
        return "search_research"

    if parsing.is_youtube_url(cleaned):
        state["input_type"] = "youtube"
        state["youtube_url"] = cleaned
        return "analyze_video"

    if parsing.is_web_url(cleaned):
        state["input_type"] = "web"
        state["web_url"] = cleaned
        return "search_research"

    # Fallback: treat as plain topic
    state["input_type"] = "topic"
    return "search_research"

