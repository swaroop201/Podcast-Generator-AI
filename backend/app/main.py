"""FastAPI application for the agentic AI research assistant."""

from __future__ import annotations

import logging

from dotenv import load_dotenv

load_dotenv()
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.graph.workflow import workflow
from app.graph.workflow_graph_meta import WORKFLOW_GRAPH
from app.services.workflow_artifact_ingest import index_workflow_outputs
from app.services.workflow_trace import run_workflow_with_trace
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    IngestRequest,
    IngestResponse,
    SourceItem,
    SourcesResponse,
    WorkflowRequest,
    WorkflowResponse,
    WorkflowTraceStep,
)
from app.services.llm_groq import get_groq_client
from app.db import init_db, create_session, add_message, get_messages, session_exists
from app.services.vector_store import query as vector_query, list_sources, count_documents

logging.basicConfig(level=logging.DEBUG if settings.DEBUG else logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown hooks."""
    init_db()
    yield


app = FastAPI(
    title="Agentic AI Research Assistant",
    description="Chat and workflow endpoints for research, reports, and podcasts.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated outputs (reports, audio) for frontend
app.mount("/outputs", StaticFiles(directory=str(settings.OUTPUT_DIR)), name="outputs")


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/tts/status")
def tts_status():
    """
    Return which TTS engine is active (if any).
    Use this to show the user whether podcast audio will be generated.
    """
    from app.services.tts_service import TTSService
    svc = TTSService()
    return {"engine": svc.engine, "available": svc.engine != "none"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    RAG-backed chat with optional session memory.
    Send full conversation in messages; pass session_id to persist. Use GET /chat/history to load a session.
    """
    try:
        client = get_groq_client()
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    messages = [{"role": m.role, "content": m.content} for m in request.messages]
    session_id = request.session_id

    if not session_id:
        session_id = create_session()
    elif not session_exists(session_id):
        session_id = create_session()

    if not messages:
        return ChatResponse(
            role="assistant",
            content="Send a message to start the conversation.",
            session_id=session_id,
        )

    user_content = messages[-1]["content"] if messages else ""
    context_parts = []
    try:
        chunks = vector_query(user_content, n_results=5)
        if chunks:
            context_parts = [c["text"] for c in chunks]
    except Exception as e:
        logger.warning("RAG retrieval failed: %s", e)
    context = "\n\n---\n\n".join(context_parts) if context_parts else ""

    if context:
        result = client.chat_with_rag(messages, context)
    else:
        result = client.chat(messages)

    add_message(session_id, "user", user_content)
    add_message(session_id, "assistant", result["content"])

    return ChatResponse(
        role=result["role"],
        content=result["content"],
        session_id=session_id,
    )


@app.get("/chat/history")
def chat_history(session_id: str):
    """Load message history for a session (for RAG chat memory)."""
    if not session_id or not session_exists(session_id):
        return {"messages": []}
    return {"messages": get_messages(session_id)}


@app.post("/ingest", response_model=IngestResponse)
def ingest_docs(request: IngestRequest):
    """
    Ingest a YouTube URL, web URL, or topic into the RAG knowledge base.
    After ingesting, chat will use this content as context.
    """
    from app.services.ingest_service import ingest
    out = ingest(request.input.strip())
    if out.get("ok"):
        return IngestResponse(
            ok=True,
            chunks_added=out["chunks_added"],
            title=out["title"],
            source_type=out["source_type"],
            source_url=out.get("source_url"),
        )
    return IngestResponse(ok=False, error=out.get("error", "Ingest failed"))


@app.get("/workflow/graph")
def workflow_graph():
    """Static LangGraph structure (nodes, edges) for control-flow UI."""
    return WORKFLOW_GRAPH


@app.get("/sources", response_model=SourcesResponse)
def get_sources():
    """List ingested sources in the RAG knowledge base."""
    sources = list_sources()
    total = count_documents()
    return SourcesResponse(
        sources=[SourceItem(title=s["title"], url=s.get("url", ""), type=s.get("type", "web"), chunk_count=s.get("chunk_count", 0)) for s in sources],
        total_chunks=total,
    )


@app.post("/workflow/run", response_model=WorkflowResponse)
def run_workflow(request: WorkflowRequest):
    """
    Run the LangGraph research workflow.

    Accepts YouTube URL, web URL, or plain topic.
    Returns report, podcast script, optional audio path, and sources.
    """
    try:
        get_groq_client()
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    import uuid

    workflow_run_id = str(uuid.uuid4())
    initial_state = {
        "workflow_run_id": workflow_run_id,
        "use_react": request.use_react,
        "workflow_mode": "react" if request.use_react else "standard",
        "user_input": request.input.strip(),
        "research_notes": "",
        "video_notes": "",
        "sources": [],
        "report_markdown": "",
        "report_path": None,
        "podcast_script": "",
        "podcast_script_path": None,
        "podcast_audio_path": None,
    }

    try:
        final_state, trace_steps = run_workflow_with_trace(workflow, initial_state)
    except Exception as e:
        logger.exception("Workflow failed: %s", e)
        return WorkflowResponse(
            input_type="unknown",
            error=str(e),
        )

    from pathlib import Path

    def to_output_url(path_value: str | None) -> str | None:
        if not path_value:
            return None
        return f"/outputs/{Path(path_value).name}"

    audio_url = to_output_url(final_state.get("podcast_audio_path"))
    report_url = to_output_url(final_state.get("report_path"))
    script_url = to_output_url(final_state.get("podcast_script_path"))

    rag_indexed = {}
    if not final_state.get("error"):
        try:
            rag_indexed = index_workflow_outputs(
                run_id=workflow_run_id,
                input_text=initial_state["user_input"],
                input_type=final_state.get("input_type", "unknown"),
                report_markdown=final_state.get("report_markdown", ""),
                report_path=final_state.get("report_path"),
                podcast_script=final_state.get("podcast_script", ""),
                podcast_script_path=final_state.get("podcast_script_path"),
                research_notes=final_state.get("research_notes", ""),
                video_notes=final_state.get("video_notes", ""),
            )
        except Exception as e:
            logger.warning("Workflow artifact RAG indexing failed for run %s: %s", workflow_run_id, e)

    return WorkflowResponse(
        input_type=final_state.get("input_type", "unknown"),
        workflow_mode=final_state.get("workflow_mode", "standard"),
        workflow_run_id=workflow_run_id,
        research_notes=final_state.get("research_notes", ""),
        video_notes=final_state.get("video_notes", ""),
        report_markdown=final_state.get("report_markdown", ""),
        report_path=report_url,
        podcast_script=final_state.get("podcast_script", ""),
        podcast_script_path=script_url,
        podcast_audio_path=audio_url,
        sources=final_state.get("sources", []),
        error=final_state.get("error"),
        rag_indexed=rag_indexed,
        workflow_trace=[WorkflowTraceStep(**s) for s in trace_steps],
    )
