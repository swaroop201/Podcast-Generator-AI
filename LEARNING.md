# Learning guide: vectors, memory, and RAG in this project

This doc answers: **what vector DB we use**, **how chunks become vectors**, **what memory we use**, and **which files to read** to understand it all.

For the full architecture and roadmap, see `TECHNICAL_DESIGN.md`.

---

## 1. What vector database do we use?

**Chroma** — a local, open-source vector database. It stores **embeddings** (vectors) plus the original text and metadata.

- **Where it lives**: `backend/data/chroma/` (or whatever `DATA_DIR` is in `.env`).
- **Collection name**: `rag_docs`.
- **Code**: `backend/app/services/vector_store.py`.

---

## 2. Are chunks converted to vectors? How?

**Yes.** Every ingested chunk is turned into a **vector** (list of floats) by an **embedding model**, then stored in Chroma.

**Flow:**

1. **Text → chunks**  
   Ingested content (YouTube transcript, web page, or search results) is split into overlapping chunks (~600 chars, 100 overlap).  
   → `backend/app/services/ingest_service.py` — `_chunk_text()`

2. **Chunks → vectors (embeddings)**  
   Each chunk is passed through **sentence-transformers** (model: `all-MiniLM-L6-v2`). The model outputs a **384-dimensional vector** per chunk.  
   → `backend/app/services/embedding_service.py` — `embed_texts()`

3. **Vectors + text + metadata → Chroma**  
   We store in Chroma:
   - `embeddings`: the vectors
   - `documents`: the original chunk text
   - `metadatas`: e.g. `source_url`, `source_title`, `source_type`  
   → `backend/app/services/vector_store.py` — `add_documents()`

At **query time** (when you send a chat message):

1. The **query** is embedded with the same model → one 384-d vector.
2. Chroma finds the **top-k** chunks whose vectors are closest (cosine similarity).
3. Those chunk **texts** are passed to the LLM as context (RAG).

So: **chunks are converted to vectors** by sentence-transformers; **Chroma** stores and searches those vectors.

---

## 3. What memory do we use?

We use **two separate “memories”**:

| Purpose | What we use | Where it lives | What’s stored |
|--------|-------------|----------------|----------------|
| **Chat conversation** | **SQLite** | `backend/data/app.db` | Sessions and messages (who said what, in which session). |
| **RAG knowledge** | **Chroma** (vector DB) | `backend/data/chroma/` | Chunk text + embeddings + metadata (source URL, title, type). |

- **SQLite** = “memory” of the **dialogue** (so we can show history and send full thread to the LLM).
- **Chroma** = “memory” of **ingested documents** (so we can retrieve relevant chunks for the current question).

---

## 4. Code you should read (in order)

Use this as a reading list to understand vectors, memory, and RAG.

### Backend

| File | What to learn |
|------|----------------|
| **`app/config.py`** | `DATA_DIR` — where SQLite and Chroma persist. |
| **`app/db/memory.py`** | **Chat memory**: SQLite tables `sessions` and `messages`; `create_session()`, `add_message()`, `get_messages()`. |
| **`app/services/embedding_service.py`** | **Text → vectors**: sentence-transformers model loading, `embed_texts()` and `embed_query()`. |
| **`app/services/vector_store.py`** | **Chroma**: `_get_collection()`, `add_documents()` (store chunks + embeddings), `query()` (search by embedding), `list_sources()`, `count_documents()`. |
| **`app/services/ingest_service.py`** | **Ingest pipeline**: get text from URL/topic → `_chunk_text()` → `add_documents()` (which uses embedding_service + vector_store). |
| **`app/main.py`** | **API**: `init_db()` on startup; `/chat` uses `get_messages()` + `vector_query()` + `add_message()`; `/ingest` calls `ingest()`; `/sources` uses `list_sources()` and `count_documents()`. |
| **`app/services/llm_groq.py`** | **RAG chat**: `chat_with_rag()` builds a system message from retrieved chunks and calls the LLM. |

### Frontend

| File | What to learn |
|------|----------------|
| **`src/App.jsx`** | `workflowResult` state lifted here so the last workflow result stays when you switch tabs (Workflow ↔ Chat ↔ Knowledge). |
| **`src/components/WorkflowPanel.jsx`** | Receives `workflowResult` and `onWorkflowResult` from App; run workflow → call `onWorkflowResult(res)` so the result lives in App. |
| **`src/components/ChatPanel.jsx`** | Uses `session_id` in `localStorage`; loads history with `chatHistory(sessionId)`; sends `session_id` with `chat()` so the backend can load/save messages. |
| **`src/components/IngestPanel.jsx`** | Calls `ingest(input)` and `getSources()`; lists ingested sources and chunk count. |
| **`src/services/api.js`** | `chat(messages, sessionId)`, `chatHistory(sessionId)`, `ingest(input)`, `getSources()` — how the frontend talks to the backend. |

---

## 5. Quick flow summary

**Ingest (Knowledge tab):**  
URL/topic → fetch text → chunk → **embed each chunk** (sentence-transformers) → **store in Chroma** (vector + text + metadata).

**Chat (RAG):**  
User message → **embed query** (sentence-transformers) → **Chroma search** (top 5 similar chunks) → build context string → **Groq** with context + **chat history** (from SQLite) → save new messages to **SQLite** → return reply.

**Workflow result:**  
Stored in **React state** in `App.jsx` (`workflowResult`), so it stays when you switch between Workflow, Knowledge, and Chat.

---

## 6. Dependencies (for vectors and memory)

- **Chroma**: `chromadb` in `requirements.txt`.
- **Embeddings**: `sentence-transformers` in `requirements.txt` (model: `all-MiniLM-L6-v2`).
- **Chat DB**: Python stdlib `sqlite3`; no extra package.

If you want to go deeper, read the files above in the order listed; that’s the same order the data flows through the system.
