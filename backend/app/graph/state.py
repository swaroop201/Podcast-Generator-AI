from __future__ import annotations

from typing import Dict, List, Literal, Optional, TypedDict


InputType = Literal["youtube", "web", "topic", "unknown"]


class Message(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


class ResearchState(TypedDict, total=False):
    """
    Shared state passed between LangGraph nodes.

    Fields are optional to allow partial updates at each step.
    """

    # Raw user input
    workflow_run_id: str
    use_react: bool
    workflow_mode: Literal["standard", "react"]
    user_input: str
    input_type: InputType

    # Parsed URLs
    youtube_url: Optional[str]
    web_url: Optional[str]

    # Collected notes
    research_notes: str
    video_notes: str

    # Source metadata: {title, url, type}
    sources: List[Dict[str, str]]

    # Final outputs
    report_markdown: str
    report_path: Optional[str]
    podcast_script: str
    podcast_script_path: Optional[str]
    podcast_audio_path: Optional[str]

    # Conversation log (for future extension)
    messages: List[Message]

    # Error message, if any
    error: Optional[str]

