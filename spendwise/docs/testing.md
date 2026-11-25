# Testing

## Automated checks

From repository root:

```bash
uv run --directory backend ruff check app tests ../ai ../eval
uv run --directory backend pytest
PYTHONPATH=backend:. uv run --project backend python -m pytest -q backend/tests eval/test_evaluation.py
cd frontend && npm run lint && npm run typecheck && npm run build
```

The 22 backend and evaluation tests cover Pydantic money/description/update validation, API route registration and sanitized health behavior, deterministic date/category/merchant/top/semantic/threshold planning, Groq tool and structured response flow with mocked provider responses, prompt injection, SQL parameterization, trace secret exclusion, bounded tool arguments, stable seed ranges, split sizes, gold SQL-baseline equivalence, and scorer behavior. No routine test sends a paid Groq request.

`alembic upgrade head --sql` verifies rendered PostgreSQL DDL without a server. A live `alembic upgrade head`, `GET /api/health`, and CRUD integration journey require Docker PostgreSQL.

## Security coverage

SQL-looking filters are passed as bound values. The agent accepts only Pydantic-validated operation names and arguments. Because the agent cannot generate SQL, there is no SQL parser/denylist or model-facing database role. Malformed provider output, unknown tools, overlarge limits, direct secret-seeking questions, and secret-free trace serialization are exercised without a Groq key.

Frontend critical flows are implemented but there is no browser automation suite yet; TypeScript, ESLint, and optimized build validate the client statically.
