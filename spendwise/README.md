# Spendwise Lite

Spendwise Lite is a local, single-user expense tracker with a natural-language spending assistant. It stores money as integer paise, keeps expense dates as calendar dates, and derives every dashboard and assistant total from saved records.

## What it does

- Add, edit, list, filter, search, paginate, and delete expenses.
- Review all-time and current-month spend, category totals, and recent transactions.
- Ask questions about date ranges, categories, merchants, averages, month comparisons, top expenses, amount thresholds, and common coffee terms such as chai and cold brew.
- Receive validated answer data, supporting records, execution steps, token/cost metadata, and an inspectable replay trace.
- Run locally with PostgreSQL 17 in Docker Compose; Groq is optional for local deterministic question handling and required for Groq tool planning and structured wording.

Screenshots: add a dashboard capture under `docs/screenshots/` after running the app. The interface is responsive and shows only backend-provided spending data.

## Architecture

```text
Next.js browser ──HTTP──> FastAPI ──async SQLAlchemy──> PostgreSQL 17
                               │                           │
                               ├── Groq tool selection     └── Alembic schema
                               ├── deterministic tools
                               └── JSONL trace/replay
```

See [architecture](docs/architecture.md), [AI behavior](docs/ai.md), and [security](docs/security.md) for boundaries and limitations.

## Stack

- Python 3.12+, FastAPI, Pydantic Settings, async SQLAlchemy 2, asyncpg, Alembic
- PostgreSQL 17 (`pgvector/pgvector:pg17` container image)
- Groq Chat Completions API over HTTPX; model defaults to `openai/gpt-oss-20b`
- Next.js 16, React 19, TypeScript, Tailwind CSS 4
- pytest, pytest-asyncio, HTTPX, Ruff, ESLint, TypeScript

## Repository structure

```text
backend/          FastAPI app, ORM, schemas, services, Alembic, backend tests
ai/               Installable Groq agent package and tool/result interfaces
frontend/          Next.js app and typed API client
eval/              Seed generator, fixed questions, scorer, benchmark runner
docs/              Architecture, setup, security, evaluation, and results
docker-compose.yml PostgreSQL 17 with persistent named volume
```

## Prerequisites

- Docker Desktop with Compose, Node.js 20.9 or newer, npm 10+, and `uv`.
- A Groq API key only for live Groq tool selection and structured response wording.
- Available local ports 5432 (PostgreSQL), 8000 (API), and 3000 (web app). Set `POSTGRES_PORT` if 5432 is occupied.

## First-time setup

From the repository root:

```bash
cp .env.example .env
```

Edit `.env` and choose a local PostgreSQL password. Keep `DATABASE_URL` in sync with the same password and port. Leave `GROQ_API_KEY` blank for deterministic local mode, or add your own Groq key. Do not commit `.env`.

Start PostgreSQL and apply the migration-managed schema:

```bash
docker compose up -d postgres
docker compose ps
uv sync --project backend
uv run --directory backend alembic upgrade head
```

The Compose service persists its data in the `postgres_data` named volume. The application does not create tables at startup; Alembic is the only schema source.

## Run the application

Open two terminals from the repository root.

Terminal 1, API:

```bash
uv run --directory backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2, web app:

```bash
cd frontend
cp .env.example .env.local
npm ci
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The API health check is [http://localhost:8000/api/health](http://localhost:8000/api/health); interactive OpenAPI docs are at [http://localhost:8000/docs](http://localhost:8000/docs).

## Example usage

1. Use **Add an expense** to enter `₹249.50`; the API stores `24950` paise.
2. Search “chai”, choose a category, edit an item, or delete it with confirmation.
3. Ask “How much did I spend on coffee including chai and cold brew?” or “Compare this month with last month.”
4. Open the answer trace at `/api/assistant/traces/{trace_id}` or replay it at `/api/assistant/traces/{trace_id}/replay`.

## Tests and checks

```bash
uv run --directory backend ruff check app tests ../ai ../eval
uv run --directory backend pytest
PYTHONPATH=backend:. uv run --project backend python -m pytest -q backend/tests eval/test_evaluation.py
cd frontend && npm run lint && npm run typecheck && npm run build
```

The PostgreSQL migration and live API journey require the Compose service to be running. Regular tests mock no paid Groq requests and do not need an API key.

## Evaluation and benchmarking

Run the reproducible main set (300 records, fixed evaluation date 2026-10-31):

```bash
PYTHONPATH=backend:. uv run --project backend python eval/runner.py --output eval/reports/main.json
```

The runner compares the deterministic planner with gold SQL-equivalent operations and reports answer, numeric, query, and record correctness. The 10 held-out cases are excluded by default. Run `--include-heldout` once only for a final score; do not use that result to tune behavior. Live Groq benchmarking is not included in this deterministic runner and requires a configured API key.

## Security model

The model never generates SQL. Its tool-call arguments are Pydantic-validated and map to a small allowlist of parameterized SQLAlchemy operations. There is no raw SQL endpoint, so multi-statement SQL, modifying SQL, and model-selected table access are not available. The app is intentionally single-user and has no authentication; run it only on a trusted local machine. More detail: [security](docs/security.md).

## Troubleshooting

- **Database health is unavailable:** run `docker compose ps`, check `.env` values and port mapping, then inspect `docker compose logs postgres`.
- **Migration cannot connect:** confirm PostgreSQL reports healthy and that `DATABASE_URL` uses the host port from `POSTGRES_PORT`.
- **Browser says API unavailable:** keep the API at port 8000, confirm `frontend/.env.local` has `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api`, then restart Next.js.
- **Groq is unavailable:** blank keys use deterministic local mode. A configured but invalid key returns a safe error/fallback and does not fabricate records.
- **Port 5432 is occupied:** set a different `POSTGRES_PORT` in `.env`, update the host port in `DATABASE_URL`, and restart Compose. Existing volumes are preserved.

## Documentation

- [Architecture](docs/architecture.md) · [Decisions](docs/decisions.md) · [Backend](docs/backend.md) · [AI](docs/ai.md)
- [Frontend](docs/frontend.md) · [Database](docs/database.md) · [Testing](docs/testing.md)
- [Evaluation](docs/evaluation.md) · [Benchmarking](docs/benchmarking.md) · [Security](docs/security.md) · [Results](docs/results.md)

## Known limitations

- The local deterministic planner supports a deliberately small set of common spending phrasings. Groq broadens intent selection, but still only calls the same fixed database tools.
- “Semantic” coffee retrieval uses explicit synonym expansion and case-insensitive text matching, not embeddings or pgvector vectors. Open-ended semantic similarity is not implemented.
- The app has no authentication or multi-user isolation; it is designed for one trusted local user.
- Groq responses, estimated prices, and rate limits depend on external provider availability and account configuration.
