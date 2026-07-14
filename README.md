# Athena AI

**An autonomous, multi-agent research assistant.** Ask a research question and
Athena plans the investigation, searches the web, reads and evaluates sources,
critiques the evidence, and writes a structured, **citation-backed** report —
showing its work in real time.

Unlike a chatbot that answers from memory, Athena behaves like a disciplined
junior analyst: it plans before acting, uses multiple real sources, cites every
claim, flags uncertainty and contradictions, and produces a report you can
inspect, refine, and export.

---

## Tech stack

| Layer        | Choice |
| ------------ | ------ |
| Backend      | FastAPI (async Python), LangGraph orchestration |
| LLM          | Pluggable: **Ollama** (free/local), **Google Gemini** (free/hosted), or **Anthropic Claude** (paid) |
| Web search   | Tavily (agent-oriented search API) |
| Database     | PostgreSQL (SQLAlchemy async + Alembic migrations) |
| Frontend     | Next.js (App Router) + TypeScript + Tailwind CSS |
| Tests        | pytest (backend) · Vitest + Testing Library + Playwright (frontend) |

---

## Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **Docker** (for the local PostgreSQL database)
- **A Tavily API key** — free, no credit card: <https://tavily.com>
- **An LLM** — pick one:
  - **Ollama** (free, local, no key): <https://ollama.com>
  - **Google Gemini** (free hosted key): <https://aistudio.google.com/apikey>
  - **Anthropic Claude** (paid key): <https://console.anthropic.com>

## Quick start

### 1. Clone

```bash
git clone https://github.com/panthk/Athena.git
cd Athena
```

### 2. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

cp .env.example .env          # then edit .env — see "Choosing an LLM" below
docker compose up -d db       # start PostgreSQL
alembic upgrade head          # create the database schema
uvicorn app.main:app --reload # → http://localhost:8000
```

If you chose **Ollama**, in a separate terminal:

```bash
ollama pull llama3.2 && ollama serve
```

### 3. Frontend

In a new terminal:

```bash
cd frontend
npm install
cp .env.local.example .env.local   # default points at http://localhost:8000
npm run dev                        # → http://localhost:3000
```

### 4. Open the app

Go to **<http://localhost:3000>**, type a research question (or pick an example),
choose a model, and hit **Research**. Watch the live activity feed as it works,
then read the cited report, inspect sources, refine, or export.

---

## Choosing an LLM

Set these in `backend/.env` (see `backend/.env.example` for the full list):

- **Free & local — Ollama** (default):
  ```env
  LLM_PROVIDER=ollama
  OLLAMA_MODEL=llama3.2
  ```
  Note: small local models are fast to set up and cost nothing, but produce
  noticeably rougher reports than a frontier model.

- **Free & hosted — Google Gemini**:
  ```env
  LLM_PROVIDER=gemini
  GEMINI_API_KEY=AIza...        # from Google AI Studio
  GEMINI_MODEL=gemini-2.0-flash
  ```

- **Paid — Anthropic Claude** (highest quality):
  ```env
  LLM_PROVIDER=anthropic
  ANTHROPIC_API_KEY=sk-ant-...
  ```

`TAVILY_API_KEY` is always required (that's how it reads the web). The website's
**Model** picker can also switch provider per request.

## API

The backend exposes a small REST API (interactive docs at `http://localhost:8000/docs`):

| Method | Path                          | Purpose                          |
| ------ | ----------------------------- | -------------------------------- |
| POST   | `/research`                   | Start a research run             |
| GET    | `/research`                   | List sessions                    |
| GET    | `/research/{id}`              | Status + plan + report + sources |
| GET    | `/research/{id}/progress`     | Live activity feed               |
| GET    | `/research/{id}/sources`      | Sources used                     |
| POST   | `/research/{id}/refine`       | Revise the report                |
| GET    | `/research/{id}/export`       | Download report (`?format=markdown` or `pdf`) |
| GET    | `/research/{id}/metrics`      | Analytics metrics                |
| GET    | `/research/{id}/evaluation`   | Quality-benchmark results        |

## Notes & limitations

- **Runs locally.** The pipeline uses in-process background tasks and an
  in-memory progress store — fine for local/single-user use; a production
  deployment would move these to a task queue and shared store.
- **Report quality tracks the model.** With Ollama's small local models the
  plumbing all works but the prose is rough; Gemini or Claude produce much
  stronger reports.
- **Not for high-stakes advice** (medical, legal, financial) — it's a research
  synthesis tool, and it surfaces uncertainty rather than hiding it.