# Verification and evaluation results

## Automated checks

- Python: 22 tests passed with pytest (one Starlette/httpx deprecation warning from the test client).
- Ruff: all backend, AI, and evaluation modules passed `ruff check`.
- Alembic: `alembic upgrade head --sql` rendered the PostgreSQL migration, including constraints, indexes, and the timestamp trigger.
- Frontend: ESLint and TypeScript checks passed; `next build` completed and prerendered `/` and `/_not-found`.
- Docker/PostgreSQL integration: not run. The local Docker daemon socket was unavailable, so a live migration, health check, and CRUD journey could not be verified.
- Groq integration: not run. No paid provider request was made; live tool selection and structured wording require a configured Groq API key.

## Deterministic evaluation

The reproducible seed contains 300 expenses across 2026-05-01 through 2026-10-31, evaluated at the fixed date 2026-10-31.

| Run | Cases | Answer | Numeric | Query | Evidence | Failure/decline |
|---|---:|---:|---:|---:|---:|---:|
| Main set | 30 | 100% | 100% | 100% | 100% | 6.67% |
| Held-out final run | 40 total (10 held out) | 97.5% | 97.5% | 97.5% | 97.5% | 10% |
| SQLite SQL baseline (main) | 30 | 100% | 100% | 100% | 100% | — |

The held-out set was scored once after the implementation and main-set checks were complete. No behavior was tuned against the held-out result. The 97.5% score means 39 of 40 total cases matched; this is the single final held-out observation, not an estimate over a broad benchmark. Both reports are committed as reproducible artifacts under `eval/reports/`. The runner is deterministic and offline: its zero tokens and zero cost are not live Groq measurements.

The mean local execution time was approximately 0.44 ms for the SQLite baseline and 0.50 ms for the deterministic planner on the main set. These in-process numbers exclude PostgreSQL/network/provider latency and are not a production benchmark.

## Scope of these results

The automated suite verifies schema validation, planner behavior, mocked Groq response handling, safety boundaries, seed reproducibility, scorer behavior, and SQL-baseline equivalence. It does not prove the unavailable live PostgreSQL journey or live Groq behavior. Coffee search uses explicit synonym expansion and case-insensitive matching; it is not an embedding benchmark.
