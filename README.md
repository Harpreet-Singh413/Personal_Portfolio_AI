# Personal Portfolio AI

A resume-grounded AI portfolio chatbot for **Harpreet Singh**, built with a **FastAPI + Groq** streaming backend and a **React + Vite** chat frontend.

On startup, the backend parses `Harpreet_Singh_Resume.pdf` into a structured Pydantic schema and answers visitor questions strictly from that parsed resume data over Server-Sent Events (SSE).

---

## Features

- **Resume-Grounded Responses**: Extracts structured details (`name`, `email`, `total_experience_yrs`, `skills`, `experiences`, `educations`, `projects`, `certifications`) from `Harpreet_Singh_Resume.pdf` during FastAPI lifespan startup and prevents fabrication outside the resume.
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
- **FastAPI** & **Uvicorn** — Async API server with lifespan startup hook
- **Groq SDK** (`AsyncGroq`, `openai/gpt-oss-20b`) — Structured JSON resume extraction & streaming chat completions
- **pypdf** — PDF text extraction
- **Pydantic** — Schema validation (`Resume`, `Experiences`, `Education`, `Chat_request`)
- **python-dotenv** — Environment variable loading

### Frontend (`frontend/`)
- **React 19** & **Vite**
- **react-markdown** + **remark-gfm** — GFM tables and Markdown formatting
- **lucide-react** — UI icons

---

## Project Structure

```text
Personal_Portfolio_AI/
├── backend/
│   ├── main.py                     # FastAPI app, resume parser & SSE /chat endpoint
│   ├── HarpreetAI.py               # Standalone CLI prototype script
│   ├── Harpreet_Singh_Resume.pdf   # Source resume PDF parsed at startup
│   ├── Dockerfile                  # Production container image (Python 3.14-slim)
│   ├── .dockerignore
│   ├── .env.example
│   └── requirements.txt            # Pinned dependencies exported from uv.lock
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
├── pyproject.toml                  # Python dependencies (requires >= 3.14)
├── .env                            # Environment variables (GROQ_API_KEY)
└── README.md
```

---

## API Reference

### `GET /`
Health check endpoint.

**Response:**
```json
{
  "greeting": "hello fastapi"
}
```

### `POST /chat`
Streams answers grounded in the parsed resume data.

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
- **Python** `>= 3.14` (and `uv` or `pip`)
- **Node.js** (v18+ recommended) and **npm**
- A **Groq API key**

### 1. Configure Environment Variables

Create or verify `.env` in the project root (or `backend/`) with your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
```

### 2. Install & Run the Backend

Install Python dependencies from the project root (using `uv`):

```bash
uv sync
```

Run FastAPI from inside the `backend/` directory (required so `Harpreet_Singh_Resume.pdf` resolves relative to the working directory):

```bash
cd backend
uvicorn main:app --reload --port 8000
```

> Wait for `Resume parsed successfully.` in the terminal logs before sending chat requests.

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
2. Set `ALLOWED_ORIGINS` on the backend (comma-separated, defaults to `*`) to restrict CORS to your deployed frontend origin.

### Backend (Docker)
Build and run the containerized FastAPI backend from the project root:

```bash
docker build -t personal-portfolio-backend ./backend
docker run --rm -p 8000:8000 -e GROQ_API_KEY=your_groq_api_key_here personal-portfolio-backend
```

Or pass an env file (and optionally restrict CORS):

```bash
docker run --rm -p 8000:8000 --env-file .env -e ALLOWED_ORIGINS=https://your-frontend-domain.com personal-portfolio-backend
```
