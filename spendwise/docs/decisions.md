
# Architecture Decision Records

## ADR-001: Python package management

Use uv for Python dependency management and virtual environments. Commit `uv.lock` to ensure reproducible installations across development environments and CI.

## ADR-002: Separation of AI and application layers

- The `ai/` package contains framework-independent AI logic.
- The `app/` package handles application-specific concerns, including API routes and orchestration. The AI layer must never import the application layer.

## ADR-003: Independent evaluation layer

The `eval/` package contains evaluation datasets, runners, and metrics. It can depend on `ai/` but cannot depend on `app/` or web frameworks.

## ADR-004: PostgreSQL and Redis

PostgreSQL with pgvector is the primary persistent datastore and vector database. Redis provides caching and transient data storage.

## ADR-005: Quality gates

Ruff, mypy, pytest, import-linter, pre-commit, and Gitleaks are used to enforce code quality, architectural boundaries, test coverage, and secret hygiene.

## ADR-006: Injecting sensitive information via `.env` into `docker-compose.yml`

Writing these sensitive and application specific secrets into `docker-compose.yml` directly could lead to the leakage of these secrets and hence can potentially put the entire application at risk.
