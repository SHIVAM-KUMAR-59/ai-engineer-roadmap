
.PHONY: up down reset-db ps db-health redis-health
.PHONY: lint test format typecheck eval precommit
.PHONY: migrate migrate-downgrade migrate-downgrade-all migrate-history migrate-check
.PHONY: generate load data data-reset

# Infrastructure
up:
	docker compose up -d --wait

down:
	docker compose down

reset-db:
	docker compose down -v
	docker compose up -d --wait

ps:
	docker compose ps

db-health:
	docker compose ps postgres

redis-health:
	docker compose exec redis redis-cli ping

# Code quality
lint:
	uv run ruff check ai app eval __tests__
	uv run ruff format --check ai app eval __tests__
	uv run mypy ai eval
	uv run lint-imports

format:
	uv run ruff format ai app eval __tests__
	uv run ruff check --fix ai app eval __tests__

typecheck:
	uv run mypy ai eval

# Tests
test:
	uv run pytest

eval:
	@echo "Evaluation runner will be implemented in a later phase."

# Git hooks
precommit:
	uv run pre-commit run --config "$$(pwd)/.pre-commit-config.yaml" --files $$(git -C .. ls-files --cached --others --exclude-standard -- spendwise/)


# Alembic
migrate:
	uv run alembic upgrade head

migrate-downgrade:
	uv run alembic downgrade -1

migrate-downgrade-all:
	uv run alembic downgrade base

migrate-history:
	uv run alembic history

migrate-check:
	uv run alembic check

# Synthetic dataset
generate:
	uv run python generate_dataset.py

load:
	uv run python -m app.db.loader

data: generate
	uv run python -m app.db.loader

data-reset: generate
	uv run python -m app.db.loader --reset
