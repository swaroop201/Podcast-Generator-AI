"""Pydantic schemas for chat and workflow API endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """A single chat message."""

    role: str = Field(..., description="system, user, or assistant")
    content: str = Field(..., description="Message content")


class ChatRequest(BaseModel):
    """Request body for POST /chat."""

    messages: list[ChatMessage] = Field(default_factory=list, description="Conversation history (optional if session_id provided)")
    session_id: str | None = Field(default=None, description="Existing session for memory")
    max_tokens: int | None = Field(default=None, description="Optional max tokens")


class ChatResponse(BaseModel):
    """Response from POST /chat."""

    role: str = "assistant"
    content: str
    session_id: str | None = None


class WorkflowRequest(BaseModel):
    """Request body for POST /workflow/run."""

    input: str = Field(
        ...,
        description="YouTube URL, web URL, or plain topic query",
        min_length=1,
    )
    use_react: bool = Field(
        default=False,
        description="Enable ReAct-style research for web/topic branch",
    )


class WorkflowTraceStep(BaseModel):
    """One LangGraph node execution step (from streamed updates)."""

    node: str
    detail: str = ""


class WorkflowResponse(BaseModel):
    """Response from POST /workflow/run."""

    input_type: str
    workflow_mode: str = "standard"
    workflow_run_id: str = ""
    research_notes: str = ""
    video_notes: str = ""
    report_markdown: str = ""
    report_path: str | None = None
    podcast_script: str = ""
    podcast_script_path: str | None = None
    podcast_audio_path: str | None = None
    sources: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None
    rag_indexed: dict[str, int] = Field(
        default_factory=dict,
        description="Chunk counts indexed in RAG for this workflow run by artifact type",
    )
    workflow_trace: list[WorkflowTraceStep] = Field(
        default_factory=list,
        description="Ordered node executions (control flow) from LangGraph stream",
    )


class IngestRequest(BaseModel):
    """Request body for POST /ingest."""

    input: str = Field(..., description="YouTube URL, web URL, or topic to ingest", min_length=1)


class IngestResponse(BaseModel):
    """Response from POST /ingest."""

    ok: bool
    chunks_added: int = 0
    title: str = ""
    source_type: str = ""
    source_url: str | None = None
    error: str | None = None


class SourceItem(BaseModel):
    title: str
    url: str
    type: str
    chunk_count: int = 0


class SourcesResponse(BaseModel):
    """Response from GET /sources."""

    sources: list[SourceItem]
    total_chunks: int = 0
