# Spendwise

**An AI-powered personal finance application.**

Spendwise is being developed with a focus on reliable AI workflows, structured financial data, and scalable application architecture.

## Tech Stack

| Category | Technology |
|---|---|
| Language | Python 3.12+ |
| Dependency Management | uv |
| Database | PostgreSQL |
| Vector Search | pgvector |
| Caching & Queues | Redis |
| Infrastructure | Docker Compose |
| Testing | pytest, pytest-cov |
| Linting & Formatting | Ruff |
| Type Checking | mypy |
| Architecture Validation | import-linter |
| Secret Scanning | Gitleaks, pre-commit |

## Project Structure

```text
spendwise/
├── ai/                     # Core AI logic and workflows
├── app/                    # Application and API layer
├── eval/                   # AI evaluation pipelines
├── tests/                  # Automated tests
├── web/                    # Frontend (Phase 5)
├── docs/                   # Architecture and design decisions
├── docker/
│   └── postgres/
│       └── init.sql        # Database initialization
├── docker-compose.yml      # Local infrastructure
├── pyproject.toml          # Project configuration
├── uv.lock                 # Locked dependencies
├── Makefile                # Development commands
└── .env.example            # Environment variable template
```

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker
- Docker Compose

## Getting Started

Spendwise is maintained inside the `ai-engineer-roadmap` repository.

Clone the repository:

```bash
git clone https://github.com/SHIVAM-KUMAR-59/ai-engineer-roadmap.git
cd ai-engineer-roadmap/spendwise
```

Install dependencies:

```bash
uv sync --locked
```

Configure environment variables:

```bash
cp .env.example .env
```

Update `.env` with your local configuration and credentials.

## Local Development

### Start infrastructure

```bash
make up
```

This starts:

- PostgreSQL with pgvector
- Redis

### Infrastructure commands

| Command | Description |
|---|---|
| `make up` | Start infrastructure |
| `make down` | Stop infrastructure |
| `make ps` | Check container status |
| `make db-health` | Check PostgreSQL health |
| `make redis-health` | Check Redis health |
| `make reset-db` | Reset database and Docker volumes |

**Warning:** `make reset-db` deletes persistent Docker volumes and all data stored in them.

### Code Quality

```bash
make lint
make format
make typecheck
```

### Tests

```bash
make test
```

### Pre-commit Hooks

```bash
make precommit
```

The quality pipeline includes formatting, linting, strict type checking, import-boundary validation, and secret scanning.

## Architecture Principles

- **Separation of concerns:** AI logic, application code, and evaluation pipelines remain independent.
- **Reproducibility:** Dependencies are managed through uv with a committed lockfile.
- **Reliability:** Automated tests, type checking, and evaluation workflows are part of development.
- **Data infrastructure:** PostgreSQL and pgvector provide relational storage and vector search capabilities.
- **Maintainability:** Architectural decisions and boundaries are documented and enforced.

## Development Status

Spendwise is under active development. The current focus is establishing the repository foundation, local infrastructure, quality tooling, and application architecture before implementing the core product.

## License

This project is licensed under the [MIT License](LICENSE).
