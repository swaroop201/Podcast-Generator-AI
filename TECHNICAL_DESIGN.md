# Technical Design and Architecture Report

This document captures the current architecture, workflow behavior, major modifications, scaling characteristics, and a roadmap for improvements.

## 1) System at a Glance

The project is a full-stack agentic research assistant composed of:

- Backend API and orchestration layer in FastAPI + LangGraph
- Frontend SPA in React + Vite
- Groq-hosted LLM for summarization, reporting, podcast script generation, and chat
- Local RAG stack (sentence-transformers embeddings + Chroma vector store)
- Session memory via SQLite
- Podcast audio via gTTS
- Local artifact persistence for report/script/audio files
- Optional ReAct research mode for web/topic branch

## 2) Backend Architecture

### 2.1 API layer

Primary entrypoint: `backend/app/main.py`

Core endpoints:

- `GET /health`: liveness
- `GET /tts/status`: current TTS engine status
- `POST /chat`: RAG chat with session memory
- `GET /chat/history`: fetch session transcript
- `POST /ingest`: ingest source text into RAG
- `GET /sources`: grouped RAG source inventory with chunk counts
- `GET /workflow/graph`: control-flow metadata for UI visualization
- `POST /workflow/run`: run end-to-end LangGraph workflow
  - accepts `use_react` to enable ReAct behavior on web/topic research

### 2.2 Orchestration layer (LangGraph)

Graph shape:

- `START` -> `router` (`route_input`)
- Branch:
  - YouTube URL -> `analyze_video`
  - Web URL / topic -> `search_research`
- Merge:
  - `create_report`
  - `create_podcast`
- `END`

Base control flow is deterministic with conditional routing. ReAct is optionally enabled inside `search_research` for web/topic research using tool-calling.

### 2.3 Domain services

- `llm_groq.py`: LLM calls for summarize/report/script/chat
- `transcript_service.py`: YouTube transcript retrieval
- `web_search_service.py` + `web_tools.py`: web retrieval and extraction
- `report_service.py`: report generation and save
- `podcast_service.py`: script and audio generation
- `tts_service.py`: gTTS integration
- `workflow_trace.py`: stream-based node execution trace extraction
- `workflow_artifact_ingest.py`: post-workflow indexing of generated artifacts into RAG
- `react_research_service.py`: ReAct agent with web search + fetch tools

### 2.4 Persistence model

- SQLite (`DATA_DIR/app.db`): sessions + messages
- Chroma (`DATA_DIR/chroma`): embeddings/documents/metadata for RAG
- Filesystem (`OUTPUT_DIR`): report markdown, podcast script, podcast audio

## 3) Frontend Architecture

Main container: `frontend/src/App.jsx`

Tabs:

- Workflow: executes `/workflow/run`, renders output
- Knowledge: manual ingest, source listing
- Chat (RAG): chat with session memory and retrieval context
- Graph & logs:
  - LangGraph control-flow diagram
  - execution trace from last run
  - knowledge graph (RAG sources/chunk counts)
  - activity stream (workflow/ingest/chat)

## 4) End-to-End Data Flows

### 4.1 Workflow run flow

1. User submits input in Workflow tab
2. Backend allocates unique `workflow_run_id` (UUID)
3. LangGraph workflow executes
   - `search_research` runs in standard or ReAct mode depending on `use_react`
4. `workflow_trace` is collected from streamed node updates
5. Report/script/audio artifacts are persisted to `OUTPUT_DIR`
6. Artifacts plus notes are chunked and indexed into Chroma with run metadata
7. API returns structured response for rendering

### 4.2 RAG chat flow

1. User sends message
2. Query embedded via sentence-transformers
3. Chroma similarity search returns top chunks
4. Retrieved text injected as context to Groq chat
5. SQLite session stores user and assistant messages
6. Response returned to UI

### 4.3 Ingest flow

1. User provides YouTube URL, web URL, or topic
2. Source text is fetched/extracted
3. Text is chunked with overlap
4. Chunks embedded and stored in Chroma with metadata
5. Source list updates in UI

## 5) Run-ID Based Artifact Architecture

A major enhancement now ensures clean run isolation.

Per workflow run:

- `workflow_run_id` is generated at request start
- report/script filenames include run-aware prefixes
- RAG chunk IDs include run and artifact identity
- metadata includes:
  - `workflow_run_id`
  - `artifact_type` (`report_markdown`, `podcast_script`, `research_notes`, `video_notes`)
  - `source_type=workflow_artifact`
  - synthetic `source_url` (`workflow://<run_id>/<artifact_type>`)
  - input text snippet and input type
  - creation timestamp
  - artifact file path

This prevents collisions when many runs are executed and enables future scoped retrieval per run.

## 6) Workflow Modes

### Standard mode (`use_react=false`)

- Branching and node transitions are deterministic
- `search_research` performs fetch/search + summarize logic
- Lower variance and easier reproducibility

### ReAct mode (`use_react=true`)

- Enabled for web/topic branch inside `search_research`
- Agent can iteratively decide which tools to call:
  - `web_search_tool(query)`
  - `fetch_url_tool(url)`
- Produces research notes from tool observations, then continues same pipeline:
  - `create_report` -> `create_podcast`

Returned response exposes `workflow_mode` (`standard` or `react`) for traceability in UI/logs.

## 7) Key Modifications Completed

- Added Graph & logs UX for observability
- Added backend workflow trace output (`workflow_trace`)
- Added static workflow graph metadata endpoint (`/workflow/graph`)
- Added run-level IDs (`workflow_run_id`) to workflow lifecycle
- Added auto-indexing of workflow outputs into RAG
- Added report/script path propagation to response and UI
- Updated source grouping logic to avoid cross-run collisions
- Stabilized frontend graph implementation (native JSX/CSS rendering)
- Added optional ReAct mode for web/topic research branch and surfaced mode in API/UI

## 8) Libraries and Technology Choices

Backend:

- FastAPI, Uvicorn
- LangGraph, LangChain
- Groq OpenAI-compatible API usage
- sentence-transformers (`all-MiniLM-L6-v2`)
- ChromaDB
- youtube-transcript-api, requests/httpx, BeautifulSoup
- gTTS
- python-dotenv
- langgraph prebuilt ReAct agent utilities

Frontend:

- React 18
- Vite

Storage:

- SQLite (memory)
- Chroma persistent local store (RAG)
- local filesystem (artifacts)

## 9) Current Workload Behavior

### Strengths

- Clear modular pipeline with explicit node boundaries
- Local persistence with low operational complexity
- Rich metadata and run traceability
- Good developer ergonomics for iteration

### Bottlenecks under higher concurrency

- Synchronous workflow execution in HTTP request path
- CPU-heavy embedding operations on local hardware
- SQLite write contention under many parallel chats
- Chroma local instance throughput limits for large corpora
- External dependency latency (Groq, gTTS, web fetch)
- In ReAct mode, additional tool steps increase token/tool-call latency

## 10) Scalability and Reliability Roadmap

### Phase 1: Reliability hardening

- Add structured logging with run/request IDs across all components
- Add retries/timeouts/circuit protection for external calls
- Add tests for routing, trace generation, artifact indexing, and response schema
- Add API-level validation for very large inputs
- Add guardrails for ReAct depth/step limits and per-run cost budgets

### Phase 2: Throughput improvements

- Move `/workflow/run` to async job queue (RQ/Celery + Redis)
- Return job ID and stream progress updates to UI
- Make TTS optional asynchronous post-processing
- Batch embedding/indexing operations and apply backpressure
- Add separate timeout policies for standard vs ReAct workflow mode

### Phase 3: Persistence upgrades

- Migrate memory from SQLite to Postgres for higher concurrent writes
- Move artifact files to object storage (S3-compatible)
- Introduce retention and archival policies

### Phase 4: Retrieval quality improvements

- Add metadata filters in chat retrieval (`workflow_run_id`, `artifact_type`, date)
- Add run-scoped chat mode ("ask only about run X")
- Add citations that expose artifact and chunk provenance in responses
- Add hybrid search (vector + lexical) for better precision

## 11) Recommended Immediate Next Tasks

1. Add optional `run_id` filter field to `POST /chat` and apply to Chroma queries.
2. Add lightweight benchmark script for:
   - workflow latency distribution
   - ingest throughput (chunks/sec)
   - query latency at increasing corpus size
3. Add tests for `workflow_artifact_ingest` metadata completeness and ID uniqueness.
4. Add a "Runs" panel in UI to list prior run IDs and quick-filter chat by selected run.
5. Add `workflow_mode` filter support in analytics/log views.

## 12) Summary

The system has evolved from a basic agentic workflow into a traceable, run-aware architecture with integrated artifact memory and optional ReAct behavior for web/topic research. The key milestones are run-scoped metadata plus RAG indexing of generated artifacts, enabling run-specific retrieval and significantly reducing ambiguity across multiple executions.
