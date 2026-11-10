
# Spendwise

AI-powered application.

## Tech Stack

- Python 3.12+
- uv
- PostgreSQL + pgvector
- Redis
- Docker Compose

## Project Structure

| Directory | Responsibility |
|---|---|
| `ai/` | Core AI logic |
| `app/` | Application and API layer |
| `eval/` | AI evaluations |
| `tests/` | Automated tests |
| `web/` | Frontend (Phase 5) |
| `docs/` | Architecture and decisions |

## Setup

Requirements: Python 3.12+, uv, Docker, Docker Compose.

```bash
git clone <repository-url>
cd spendwise

uv sync --locked
cp .env.example .env
```

## Development

```bash
make up
make lint
make test
```

## License

MIT
