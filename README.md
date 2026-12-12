# Personal Portfolio AI

A RAG-powered portfolio chatbot for **Harpreet Singh**, built with a **FastAPI + Qdrant + FastEmbed + Groq** streaming backend and a **React + Vite** chat frontend.

On startup, the backend loads `backend/knowledge_base.json`, generates vector embeddings with `all-MiniLM-L6-v2`, and indexes them in **Qdrant**. When a visitor asks a question, it retrieves the most relevant context chunks via cosine similarity search and streams a grounded answer from **Groq** over Server-Sent Events (SSE).

---

## Features

- **RAG Knowledge Retrieval**: Converts sections of `knowledge_base.json` into focused chunks (including individual project chunks and a projects overview), embeds them with `fastembed` (`sentence-transformers/all-MiniLM-L6-v2` via ONNX Runtime, 384-dim vectors), and indexes them in Qdrant (`"Harry Knowledge base"` collection, cosine distance).
- **Grounded Context Responses**: Retrieves the top matching chunks per query from Qdrant and instructs the LLM to answer strictly from the retrieved context without inventing facts.
- **Real-Time Token Streaming**: Streams LLM responses token-by-token from `POST /chat` via `text/event-stream` (SSE).
- **Rich Markdown Rendering**: Supports GitHub-Flavored Markdown (`react-markdown` + `remark-gfm`) including tables, bullet/numbered lists, headings, blockquotes, and code blocks.
- **Interactive Chat UX**:
  - Live backend connectivity indicator (`GET /` health check)
  - Suggested starter prompts tailored to skills, experience, projects, and education
  - Stop-generation control mid-stream (`AbortController`)
  - Copy response to clipboard & retry on failed requests
  - Zero-CORS local dev setup via Vite proxy

---

## Tech Stack

### Backend (`backend/`)
- **FastAPI** & **Uvicorn** — Async API server with CORS middleware and SSE streaming
- **Qdrant** (`qdrant-client`) — Vector database storing embedded portfolio sections (`Distance.COSINE`, 384 dimensions)
- **FastEmbed** (`fastembed`, `sentence-transformers/all-MiniLM-L6-v2` ONNX) — Lightweight local embedding model (no PyTorch overhead) for knowledge base indexing and query vectorization
- **Groq SDK** (`AsyncGroq`, `openai/gpt-oss-20b`) — Streaming chat completions grounded in retrieved Qdrant context
- **Pydantic** & **python-dotenv** — Request validation and environment configuration

### Frontend (`frontend/`)
- **React 19** & **Vite**
- **react-markdown** + **remark-gfm** — GFM tables and Markdown formatting
- **lucide-react** — UI icons

---

## Project Structure

```text
Personal_Portfolio_AI/
├── backend/
│   ├── main.py                     # FastAPI app, Qdrant RAG indexing/search & SSE /chat endpoint
│   ├── knowledge_base.json         # Structured portfolio knowledge base indexed into Qdrant
│   ├── HarpreetAI.py               # Standalone CLI prototype script
│   ├── Harpreet_Singh_Resume.pdf   # Source resume PDF
│   ├── pyproject.toml              # Python dependencies (requires >= 3.14)
│   ├── uv.lock
│   ├── Dockerfile                  # Container image setup (Python 3.14-slim)
│   ├── .dockerignore
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/chat.js             # Health check & fetch-based SSE stream reader
│   │   ├── components/
│   │   │   ├── ChatMessage.jsx     # Message bubbles, copy & retry actions
│   │   │   ├── MarkdownContent.jsx # GFM Markdown & table renderer
│   │   │   └── WelcomeScreen.jsx   # Starter prompt cards
│   │   ├── App.jsx                 # Chat state, streaming & composer
│   │   ├── index.css               # Responsive dark theme & Markdown styles
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js              # Proxies /chat and /api/health to FastAPI
│   └── .env.example
├── .gitignore
└── README.md
```

---

## API Reference

### `GET /`
Basic greeting / connectivity check.

**Response:**
```json
{
  "greeting": "hello fastapi"
}
```

### `GET /health` (`HEAD /health`)
Health check endpoint for deployment probes and uptime monitors.

**Response:**
```json
{
  "status": "ok"
}
```

### `POST /chat`
Embeds the user's question, retrieves the top 3 matching chunks from Qdrant, and streams the grounded LLM response.

**Request Body:**
```json
{
  "question": "What technologies and skills does Harpreet know?"
}
```

**Response (`text/event-stream`):**
```text
data: {"token": "Harpreet "}

data: {"token": "knows..."}

data: [DONE]
```

---

## Getting Started

### Prerequisites
- **Python** `>= 3.14` (and `uv`)
- **Node.js** (v18+ recommended) and **npm**
- A **Groq API key**
- A **Qdrant** instance (Qdrant Cloud or local Qdrant URL + API key)

### 1. Configure Environment Variables

Create `backend/.env` with your Groq and Qdrant credentials:

```env
GROQ_API_KEY=your_groq_api_key_here
QDRANT_URL=https://your-qdrant-cluster-url
QDRANT_API_KEY=your_qdrant_api_key_here
ALLOWED_ORIGINS=http://localhost:5173
```

### 2. Install & Run the Backend

Install dependencies and run FastAPI from inside `backend/` (required so `knowledge_base.json` and `backend/.env` resolve properly):

```bash
cd backend
uv sync
uv run uvicorn main:app --reload --port 8000
```

> Wait for `uploaded to qdrant....` in the terminal logs before sending chat requests.

### 3. Install & Run the Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

> **Windows PowerShell note:** If `npm` is blocked by execution policy (`npm.ps1 cannot be loaded`), use `npm.cmd install` and `npm.cmd run dev`.

Open **http://localhost:5173** in your browser. Vite proxies `/chat` and `/api/health` to `http://127.0.0.1:8000` automatically.

---

## Building for Production

### Frontend
```bash
cd frontend
npm run build
```

This outputs the static bundle to `frontend/dist/`. If you host the frontend separately from FastAPI without the Vite dev proxy:
1. Set `VITE_API_BASE_URL` (see `frontend/.env.example`) to your backend URL before building.
2. Set `ALLOWED_ORIGINS` on the backend (comma-separated, e.g. `https://your-frontend-domain.com`) to allow requests from your deployed frontend origin.

### Backend (Docker)
Build and run the containerized FastAPI backend from `backend/`:

```bash
docker build -t personal-portfolio-backend ./backend
docker run --rm -p 8000:8000 --env-file backend/.env personal-portfolio-backend
```
