# AI Interview Coach

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black?logo=next.js)](https://nextjs.org/)
[![OpenAI](https://img.shields.io/badge/OpenAI-LLM-412991?logo=openai&logoColor=white)](https://platform.openai.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG-orange)](https://www.trychroma.com/)
[![Status](https://img.shields.io/badge/status-functional%20MVP-brightgreen)]()

**AI-powered interview preparation assistant built with LLM and RAG.**

A full-stack application that helps candidates analyze job descriptions, generate
role-specific interview questions, improve answers using the STAR framework, and
prepare concise self-presentations. The assistant combines an OpenAI chat model
with retrieval from a local ChromaDB knowledge base, while keeping a short
in-memory conversation history for each session.

> This is a functional full-stack portfolio project / MVP, not a production-ready
> SaaS. See [Limitations](#limitations) for the current scope.

![AI Interview Coach interface](docs/screenshots/vacancy-analysis.png)

## Overview

Preparing for an interview often means juggling a job description, generic question
lists, and unstructured notes. AI Interview Coach puts these tasks into one chat
workspace:

- paste a vacancy and get a structured breakdown of requirements and possible risks;
- generate technical, behavioral, and motivation questions for a chosen role;
- turn a rough answer draft into a structured STAR answer;
- assemble a 60–90 second self-presentation pitch.

The frontend is a Next.js chat interface; the backend is a FastAPI service that
orchestrates session state, RAG retrieval, prompt construction, OpenAI calls, and
action logging.

## Screenshots / Demo

The UI is in Russian. The screenshots below show the application running locally
with real responses from the assistant.

### Vacancy analysis

Structured analysis of a job description: requirements, technical skills, and
expected interview questions.

![Vacancy analysis](docs/screenshots/vacancy-analysis.png)

### Question generation

Role-specific interview questions, including technical questions and behavioral
questions with STAR hints.

![Question generation](docs/screenshots/question-generation.png)

### STAR answer practice

An improved STAR answer (Situation, Task, Action, Result) built from the
candidate's rough draft.

![STAR practice](docs/screenshots/star-practice.png)

### Self-presentation

A ready-to-use self-presentation pitch tailored to the target role.

![Self-presentation](docs/screenshots/self-presentation.png)

## Features

The assistant supports four modes. The mode is sent with each chat request and
selects the corresponding instruction block in the system prompt.

| Mode ID | UI label | What it does |
|---|---|---|
| `vacancy_analysis` | Анализ вакансии | Extracts key requirements, skills, risks, and expected questions from a vacancy. |
| `questions` | Генерация вопросов | Generates technical, behavioral, and motivation questions for a role; behavioral questions include STAR hints. |
| `answer_practice` | Проработка ответа | Rewrites a candidate's draft into a structured STAR answer and adds improvement recommendations. |
| `self_presentation` | Самопрезентация | Builds a 60–90 second pitch covering experience, strengths, and value for the role. |

Additional capabilities:

- **Local RAG knowledge base** — semicolon-separated CSV rows and text documents
  are embedded with OpenAI and stored in a persistent ChromaDB collection.
- **Role selection** — the frontend offers common roles as suggestions and also
  allows typing any profession manually.
- **Session-based chat** — each conversation has a `session_id`; recent messages
  are kept in backend memory to preserve context.
- **Action logging** — session creation, chat requests, and session views are
  written to a local SQLite database.
- **Swagger UI** — interactive API docs are available at
  `http://localhost:8000/docs`.
- **Demo fallback** — the app starts without an API key so the UI and endpoints
  can be smoke-tested, but LLM answers and semantic retrieval are disabled.

## Architecture

```mermaid
flowchart TD
    U[User] --> FE[Next.js Frontend]
    FE --> API[FastAPI Backend]

    API --> S[Session Store<br/>In-memory]
    API --> RAG[RAG Service]
    API --> LOG[(SQLite Action Logs)]

    RAG --> EMB[OpenAI Embeddings]
    EMB --> CH[(ChromaDB)]
    CSV[CSV / Text Knowledge Base] --> CH

    API --> PB[Prompt Builder]
    S --> PB
    RAG --> PB

    PB --> LLM[OpenAI GPT-4o-mini]
    LLM --> API
    API --> FE
```

- **Frontend (Next.js)** — chat UI, mode selector, profession input, checklist panel,
  and calls to the backend API.
- **FastAPI backend** — creates sessions, validates requests, retrieves RAG context,
  builds the prompt, calls the LLM, and stores messages for the session.
- **Session store** — in-memory dictionary of sessions. It is not persisted to disk,
  so history is lost when the backend restarts.
- **RAG service** — embeds the knowledge base, stores it in ChromaDB, and retrieves
  top-k relevant documents for a query.
- **Prompt builder** — combines the base system prompt, mode instructions, and
  retrieved knowledge-base context.
- **SQLite action log** — records user actions and request metadata; it does not
  store conversation messages.
- **OpenAI** — generates embeddings for RAG and chat completions for answers.

### How the prompt is built

For each `POST /api/chat` request:

1. A retrieval query is formed from `profession`, `mode`, and the user's `message`.
2. The RAG service retrieves the top-k relevant documents.
3. The system prompt is assembled from:
   1. the base prompt in `backend/app/prompts/system_prompt.txt`;
   2. the selected mode instruction block from `prompt_builder.py`;
   3. the retrieved RAG context.
4. The chat completion request is sent with the messages in this order:
   1. system prompt (base + mode + RAG context);
   2. prior conversation history for the session (up to `HISTORY_LIMIT` stored messages);
   3. the current user message.
5. The user message and assistant answer are appended to the session, and the
   session is trimmed to the last `HISTORY_LIMIT` messages (default `12`).
6. The action and request metadata are written to SQLite.

Conversation history and RAG context are separate layers: history keeps the
dialogue coherent, while RAG provides reference material from the knowledge base.

## RAG Pipeline

The assistant uses Retrieval-Augmented Generation to ground responses in a local
interview knowledge base.

1. Knowledge files are discovered recursively in `RAG_DATA_DIR` (`backend/data` by default).
2. CSV files are parsed row by row (`;` delimiter); each row becomes one document
   formatted as `column: value | column: value ...`.
3. Text files (`.txt`, `.md`) are loaded as a single document per file.
4. OpenAI `text-embedding-3-small` generates an embedding for each document.
5. Documents, metadata, and embeddings are stored in persistent ChromaDB at
   `CHROMA_PATH` (`backend/data/chroma`).
6. On startup, the index is built only if the collection is empty.
7. For each chat query, the backend retrieves the top-k relevant records
   (`RAG_TOP_K`, default `5`).
8. Retrieved documents are inserted into the system prompt as context.

Supported file extensions: `.csv`, `.txt`, `.md`. Hidden files, the Chroma
directory, and unsupported files (for example, `.db` files) are skipped.

### Knowledge Base

| File | Rows | Contents |
|---|---|---|
| `backend/data/questions.csv` | 18 | Interview questions by role/topic. |
| `backend/data/star_examples.csv` | 14 | STAR answer examples. |
| `backend/data/checklists.csv` | 16 | Interview preparation checklists. |

No advanced chunking, reranking, hybrid search, or metadata filtering is
implemented. CSV rows are indexed individually; a text file is indexed as one
document and is not split.

### Updating the index

The collection is **not** re-indexed automatically when knowledge files change.
To rebuild it:

1. Stop the backend.
2. Delete the local Chroma store (`backend/data/chroma`), or point `CHROMA_PATH`
   to a new empty directory.
3. Restart the backend — `ensure_index()` will build the collection again.

If you first ran the project in demo mode (without `OPENAI_API_KEY`), delete
`backend/data/chroma` before running with a real key. Demo embeddings are
length-based placeholders and are not compatible with real embedding vectors.

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Backend API | Python, FastAPI, Uvicorn | REST API, request validation, app lifecycle |
| Backend config | pydantic-settings, python-dotenv | Loading settings from `.env` |
| LLM | OpenAI `gpt-4o-mini` | Chat responses and mode-specific guidance |
| Embeddings | OpenAI `text-embedding-3-small` | Vector representations for RAG |
| Vector store | ChromaDB (`PersistentClient`) | Local persistent vector storage and retrieval |
| Knowledge processing | pandas | Reading CSV knowledge files |
| Action logging | SQLite (`sqlite3`) | Local log of user actions |
| Frontend | Next.js 14 (App Router), React 18, TypeScript | Chat interface and API integration |

## API

Base URL: `http://localhost:8000`

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Backend health check. |
| `POST` | `/api/sessions` | Create a new chat session for a mode. |
| `GET` | `/api/sessions/{session_id}` | Retrieve session metadata and message history. |
| `POST` | `/api/chat` | Send a message to the assistant and receive an answer. |

Interactive API documentation: `http://localhost:8000/docs`

### Examples

Create a session:

```bash
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"mode": "vacancy_analysis"}'
```

Response:

```json
{
  "session_id": "0d8c6d3e-4c1a-4f37-9d0e-7e7a6f3b2a11",
  "mode": "vacancy_analysis"
}
```

Send a chat message (`profession` is optional):

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "<SESSION_ID>",
    "mode": "vacancy_analysis",
    "profession": "Backend Python",
    "message": "Analyze this job description: ..."
  }'
```

Response:

```json
{
  "session_id": "<SESSION_ID>",
  "mode": "vacancy_analysis",
  "answer": "...",
  "retrieved_context": ["..."]
}
```

`retrieved_context` contains the documents returned by the RAG service, which is
useful for inspecting retrieval results. Retrieve session history:

```bash
curl http://localhost:8000/api/sessions/<SESSION_ID>
```

Response:

```json
{
  "session_id": "<SESSION_ID>",
  "mode": "vacancy_analysis",
  "messages": [
    {
      "role": "user",
      "content": "...",
      "timestamp": "2026-01-01T12:00:00"
    }
  ]
}
```

## Project Structure

```text
ai_interview_coach/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app, CORS, startup, /health
│   │   ├── config.py               # Environment-based settings
│   │   ├── database.py             # In-memory SessionStore
│   │   ├── models.py               # Session and Message dataclasses
│   │   ├── schemas.py              # Pydantic request/response models
│   │   ├── routes/
│   │   │   ├── chat.py             # POST /api/chat
│   │   │   └── sessions.py         # POST/GET /api/sessions
│   │   ├── services/
│   │   │   ├── database_logger.py  # SQLite action logger
│   │   │   ├── llm_service.py      # OpenAI chat completion wrapper
│   │   │   ├── prompt_builder.py   # Mode instructions + system prompt builder
│   │   │   └── rag_service.py      # ChromaDB indexing and retrieval
│   │   └── prompts/
│   │       └── system_prompt.txt   # Base assistant instructions
│   ├── data/
│   │   ├── checklists.csv
│   │   ├── questions.csv
│   │   ├── star_examples.csv
│   │   ├── chroma/                 # Generated vector store (git-ignored)
│   │   └── action_logs.db          # Generated SQLite log (git-ignored)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app/
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   └── page.tsx                # Chat UI and API calls
│   ├── package.json
│   ├── package-lock.json
│   └── tsconfig.json
├── docs/
│   └── screenshots/
│       ├── vacancy-analysis.png
│       ├── question-generation.png
│       ├── star-practice.png
│       └── self-presentation.png
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.11+ (tested with Python 3.12)
- Node.js 18.17+ (recommended: Node.js 20 LTS) and npm
- Optional: an OpenAI API key. Without it, the app runs in demo fallback mode.

### 1. Backend

Run these commands from the project root:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` and set `OPENAI_API_KEY` if you want real LLM answers and
semantic RAG retrieval. Then start the server:

```bash
uvicorn app.main:app --reload --port 8000
```

On macOS/Linux, make sure the virtual environment is activated before running
`uvicorn` (or use `.venv/bin/uvicorn`). The backend is available at
`http://localhost:8000`, and Swagger UI at `http://localhost:8000/docs`.

On startup, the backend initializes the SQLite log database and builds the RAG
index if the Chroma collection is empty. If `OPENAI_API_KEY` is missing, the
app still starts in demo mode; see [Limitations](#limitations) for details.

### 2. Frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

The frontend calls `http://localhost:8000` by default. To use another backend
URL, create `frontend/.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Configuration

Backend settings are read from `backend/.env`:

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | empty | Enables OpenAI chat and embedding calls. Use `backend/.env`, never commit it. |
| `OPENAI_CHAT_MODEL` | `gpt-4o-mini` | Chat model used for answers. |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model used for RAG. |
| `RAG_DATA_DIR` | `data` | Directory scanned for knowledge files (relative to `backend/`). |
| `RAG_TOP_K` | `5` | Number of retrieved documents per query. |
| `RAG_COLLECTION_NAME` | `interview_knowledge` | ChromaDB collection name. |
| `CHROMA_PATH` | `data/chroma` | Persistent ChromaDB directory. |
| `HISTORY_LIMIT` | `12` | Maximum number of stored messages per session. |
| `SQLITE_DB_PATH` | `data/action_logs.db` | SQLite file for the action log. |
| `LOG_LEVEL` | `DEBUG` | Backend logging level (`DEBUG`, `INFO`, etc.). |

## Customization

### Adding a new profession or role

1. Add rows to `backend/data/questions.csv` for the new role.
2. Add relevant STAR examples to `backend/data/star_examples.csv`.
3. Optionally add checklists to `backend/data/checklists.csv`.
4. Adjust mode instructions in `backend/app/services/prompt_builder.py` if needed.
5. Update the base assistant role, style, and constraints in
   `backend/app/prompts/system_prompt.txt`.
6. Optionally add the role to `PROFESSION_OPTIONS` in `frontend/app/page.tsx`
   (the input also accepts arbitrary roles).
7. Rebuild the RAG index: stop the backend, delete `backend/data/chroma`, and
   restart it.

### Adding knowledge files

Place `.csv`, `.txt`, or `.md` files in `backend/data` (or a directory configured
via `RAG_DATA_DIR`). CSV files must be semicolon-separated (`;`) because the RAG
service uses `pandas.read_csv(..., sep=";")`. Each row becomes one indexed
document; text files are indexed as a single document, so very large text files
can exceed the embedding model's input limit.

Do not store secrets, API keys, or personal candidate data in the knowledge
directory. Generated artifacts (`data/chroma/`, `data/*.db`) and `.env` are
git-ignored.

## Quality Checks

Automated tests are not included yet. The following manual checks can be used to
verify the core flow locally:

- [ ] Backend starts and `GET /health` returns `{"status": "ok", ...}`.
- [ ] `POST /api/sessions` creates a session and returns a `session_id`.
- [ ] `POST /api/chat` returns `answer` and `retrieved_context`.
- [ ] `GET /api/sessions/{session_id}` returns the stored message history.
- [ ] All four modes return mode-appropriate answers in the UI.
- [ ] Changing knowledge files and rebuilding `data/chroma` updates retrieval.
- [ ] Starting without `OPENAI_API_KEY` shows the demo-mode response.
- [ ] `.env`, `backend/data/chroma/`, and `backend/data/*.db` are not tracked by Git.

## Limitations

- **In-memory sessions:** conversation history is stored in backend memory and is
  lost on restart. SQLite stores action logs, not chat messages.
- **No authentication:** there are no user accounts or access control; anyone who
  can reach the API can create sessions and send messages.
- **No automatic re-indexing:** the RAG collection is built only when empty.
  Knowledge file changes require deleting/rebuilding the Chroma store.
- **No text chunking:** each CSV row or text file is one embedding input; large
  documents can exceed the embedding model's input token limit.
- **Demo fallback is not semantic search:** without `OPENAI_API_KEY`, embeddings
  are placeholder vectors based on text length and the chat endpoint returns a
  fixed demo message instead of an LLM answer. This mode is only for UI/API
  smoke testing.
- **Development CORS configuration:** `backend/app/main.py` currently allows all
  origins with credentials enabled. Restrict `allow_origins` before deploying
  publicly.
- **Data and answers:** sample knowledge files are test data. The assistant can
  make mistakes and does not guarantee interview success; responses should be
  adapted to the candidate's real experience, and real data should be anonymized.
- **Automated tests/CI:** not implemented yet.

## Future Improvements

- Persistent session storage instead of in-memory session management.
- Authentication and user-specific conversation history.
- Incremental RAG indexing and knowledge base updates.
- Document chunking for large knowledge sources.
- Improved retrieval quality and relevance evaluation.
- Automated backend and frontend tests, plus CI.
- More detailed observability and error handling.
- Conversation export and Markdown rendering in the frontend.
- Docker-based local deployment.
