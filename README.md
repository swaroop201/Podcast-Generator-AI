# Agentic AI Research Assistant

Production-style MVP with a FastAPI backend and React frontend. Uses LangGraph, LangChain, Groq, and gTTS for free podcast audio.

- Deep design doc: `TECHNICAL_DESIGN.md`
- Implementation notes: `LEARNING.md`

## Architecture Overview

```
User Input (YouTube URL | Web URL | Topic)
        │
        ▼
┌───────────────────┐
│  LangGraph Router  │  → youtube → analyze_video (standard)
│                   │  → web     → search_research (standard or ReAct)
│                   │  → topic   → search_research (standard or ReAct)
└───────────────────┘
        │
        ▼
┌───────────────────┐     ┌───────────────────┐
│  analyze_video    │     │  search_research  │
│  (YouTube)        │     │  (Web / topic)    │
└────────┬──────────┘     └────────┬──────────┘
         │                         │
         └────────────┬────────────┘
                      ▼
            ┌───────────────────┐
            │  create_report     │  → Markdown report
            └────────┬──────────┘
                     ▼
            ┌───────────────────┐
            │  create_podcast    │  → Script + optional TTS audio
            └───────────────────┘
```

- **Backend**: FastAPI, LangGraph, LangChain, Groq (OpenAI-compatible)
- **Frontend**: React + Vite
- **LLM**: Groq only (`base_url=https://api.groq.com/openai/v1`)
- **TTS**: gTTS (Google Text-to-Speech), free, no API key, outputs MP3
- **Persistence**: `OUTPUT_DIR` (reports, audio), `DATA_DIR` (SQLite + Chroma)
- **Memory**: Chat sessions stored in SQLite; conversation history is restored per session
- **RAG**: Ingest YouTube URLs, web URLs, or topics into Chroma; chat uses retrieved chunks as context (sentence-transformers + Chroma, local and free)
- **Workflow memory to RAG**: Generated report/script/notes are auto-indexed into RAG with `workflow_run_id` metadata

## Setup

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your Groq API key:

```bash
cp .env.example .env
```

Edit `.env`:

```
GROQ_API_KEY=your_key_here
```

Get a key at [Groq Console](https://console.groq.com).

### 2. Frontend

```bash
cd frontend
npm install
```

### 3. Run

**Terminal 1 – Backend:**

```bash
cd backend
python -m uvicorn app.main:app --reload
```

**Terminal 2 – Frontend:**

```bash
cd frontend
npm run dev
```

- Backend: http://127.0.0.1:8000
- Frontend: http://localhost:3000  
- API docs: http://127.0.0.1:8000/docs

## Environment Variables

| Variable        | Required | Default                    | Description                           |
|----------------|----------|----------------------------|---------------------------------------|
| `GROQ_API_KEY` | Yes      | -                          | Groq API key                          |
| `GROQ_MODEL`   | No       | `llama-3.1-8b-instant`     | Groq model name                       |
| `GROQ_BASE_URL`| No       | `https://api.groq.com/openai/v1` | Groq API base URL              |
| `TTS_ENABLED`  | No       | `true`                     | Enable podcast audio (gTTS)           |
| `TTS_LANG`     | No       | `en`                       | gTTS language code                    |
| `OUTPUT_DIR`   | No       | `outputs`                  | Directory for reports and audio       |
| `DATA_DIR`     | No       | `data`                     | SQLite + Chroma (chat memory + RAG)   |
| `DEBUG`        | No       | `false`                    | Enable debug logging                  |

## Workflow Modes

`POST /workflow/run` supports two modes:

- **Standard mode** (`use_react=false`, default): deterministic web/topic summarization path.
- **ReAct mode** (`use_react=true`): web/topic branch uses a tool-calling ReAct agent (`web_search_tool`, `fetch_url_tool`) before report/podcast generation.

Notes:

- YouTube branch currently remains standard (`analyze_video`).
- Response includes `workflow_mode` and `workflow_run_id`.
- Workflow artifacts are indexed to RAG with run-scoped metadata for later chat retrieval.

## Podcast Audio (TTS)

The app uses **gTTS** (Google Text-to-Speech): free, no API key, works on all platforms.

1. **Install** (included in `requirements.txt`): `pip install gtts`
2. **Enable** in `.env`: `TTS_ENABLED=true` and optionally `TTS_LANG=en`
3. Run a workflow; the podcast step generates an MP3 and the UI shows a play button.

To disable podcast audio, set `TTS_ENABLED=false`. The workflow still produces the script.

Check status:

- **API:** `GET http://127.0.0.1:8000/tts/status` -> `{"engine": "gtts", "available": true}` (or `"none"` if disabled/unavailable)

## RAG & memory

- **Knowledge base**: Use the **Knowledge** tab (or `POST /ingest`) to add YouTube URLs, web URLs, or topics. Content is chunked, embedded with sentence-transformers, and stored in Chroma. No API key for embeddings; runs locally.
- **Chat (RAG)**: The **Chat (RAG)** tab sends your message to Groq with retrieved chunks from Chroma as context. If nothing is ingested, chat works as normal LLM chat.
- **Memory**: Each chat has a session (stored in SQLite). The frontend keeps `session_id` in localStorage and loads history via `GET /chat/history?session_id=`, so the agent “remembers” the conversation.

## Deploy for free

You can run this stack on free tiers:

| Component   | Option | Notes |
|------------|--------|--------|
| **Frontend** | [Vercel](https://vercel.com) or [Netlify](https://netlify.com) | Connect your repo; build command `npm run build`, output `frontend/dist`. Set env `VITE_API_URL` to your backend URL. |
| **Backend**  | [Render](https://render.com) (Web Service) or [Railway](https://railway.app) | Free tier: Render sleeps after inactivity (cold start); Railway has a free allowance. Set `GROQ_API_KEY`, `DATA_DIR` (or default `data`), `OUTPUT_DIR`. |
| **LLM**      | [Groq](https://console.groq.com) | Free tier with rate limits. |
| **TTS**      | gTTS | Free; needs network when generating audio. |
| **RAG**      | Chroma + sentence-transformers | Local to the backend; no extra cost. On Render/Railway, `DATA_DIR` is ephemeral unless you add a volume (if the plan supports it). For persistence, consider a free DB (e.g. SQLite on a persistent disk or external store). |

After deployment, set the frontend env `VITE_API_URL` to `https://your-backend.onrender.com` (or your backend URL) so the chat and ingest calls hit the right API.

## Sample Requests

### Chat

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "What is LangGraph?"}]}'
```

With session (memory): include `"session_id": "uuid-from-previous-response"`.

### Ingest (RAG knowledge base)

```bash
curl -X POST http://127.0.0.1:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"input": "https://www.youtube.com/watch?v=VIDEO_ID"}'
```

```bash
curl -X POST http://127.0.0.1:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"input": "https://example.com/article"}'
```

```bash
curl http://127.0.0.1:8000/sources
```

### Workflow

```bash
curl -X POST http://127.0.0.1:8000/workflow/run \
  -H "Content-Type: application/json" \
  -d '{"input": "https://www.youtube.com/watch?v=VIDEO_ID", "use_react": false}'
```

```bash
curl -X POST http://127.0.0.1:8000/workflow/run \
  -H "Content-Type: application/json" \
  -d '{"input": "https://example.com/article", "use_react": true}'
```

```bash
curl -X POST http://127.0.0.1:8000/workflow/run \
  -H "Content-Type: application/json" \
  -d '{"input": "climate change 2024", "use_react": true}'
```

## Project Structure

```
backend/
  app/
    main.py              # FastAPI app, /chat, /workflow/run, /health
    config.py            # Env-based settings
    graph/
      state.py           # TypedDict state
      router.py          # Input-type routing
      workflow.py        # LangGraph workflow
      nodes/             # search_research, analyze_video, create_report, create_podcast
    services/            # llm_groq, tts, transcript, web_search, report, podcast
    tools/               # youtube_tools, web_tools
    schemas/             # Pydantic models
    utils/               # prompts, parsing, storage
  requirements.txt
  .env.example

frontend/
  src/
    components/          # ChatPanel, WorkflowPanel, ReportView
    pages/
    services/            # api.js
  package.json
```

## What to Run First

1. Set `GROQ_API_KEY` in `.env`
2. Start backend: `uvicorn app.main:app --reload`
3. Start frontend: `npm run dev`
4. Open http://localhost:3000
5. Use the Workflow tab for URLs/topics, or the Chat tab for normal conversation
