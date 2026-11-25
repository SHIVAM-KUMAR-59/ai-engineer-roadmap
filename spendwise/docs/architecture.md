# Architecture

Spendwise is a local single-user web application. The browser talks to FastAPI over JSON. FastAPI owns validation, writes, health, and the database session. The installable `spendwise-ai` package owns intent planning, Groq requests, answer validation, token/cost accounting, and trace/replay. It receives an `ExpenseTools` protocol; the FastAPI host injects `DatabaseExpenseTools`, the only implementation that can query expense records.

```text
frontend/src/lib/api.ts
          │ HTTP JSON
          ▼
backend/app/api ──> backend/app/services ──> SQLAlchemy AsyncSession
          │                                      │
          │ ExpenseTools protocol                ▼
          └──────────────> ai/spendwise_ai   PostgreSQL 17
                             ├─ planner/Groq       ▲
                             ├─ response schemas   └─ Alembic migration
                             └─ JSONL trace/replay
```

## Data flow

1. The web app sends integer paise, ISO calendar dates, and explicit filters.
2. Pydantic validates incoming fields; CRUD services use parameterized SQLAlchemy statements.
3. The assistant rejects direct secret-seeking prompts, asks Groq to select one named tool when configured (or uses deterministic matching locally), validates tool arguments, and passes them through `ExpenseTools`.
4. The database adapter performs bounded `SELECT` aggregates and returns typed values plus at most 20 evidence records.
5. Groq may provide constrained wording in a separate structured-output request. The server retains the database-derived numeric result and formats every number itself.
6. The response is validated as `AgentResponse` and a secret-free trace is appended for inspection and replay.

## Boundaries

- `backend/app/api`: HTTP input/output and status codes.
- `backend/app/schemas`, `models`, `db`, `services`: persistence and CRUD contracts.
- `ai/spendwise_ai`: provider-specific agent with no database model imports.
- `backend/app/services/assistant_tools.py`: fixed SQLAlchemy tools implementing the AI protocol.
- `frontend`: consumes API contracts; no dashboard values are fabricated locally.
- `eval`: synthetic reproducible records and offline scorer; never writes user data.

No auth, multi-user partitioning, cache, background worker, raw SQL generation, or deployment platform is part of this design.
