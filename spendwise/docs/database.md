# Database and migrations

PostgreSQL 17 runs from `pgvector/pgvector:pg17` in `docker-compose.yml` with named volume `postgres_data`. The extension image is retained for local compatibility, but this schema does not create vector columns because retrieval currently uses curated lexical synonyms.

## Expense table

`expenses` contains UUID `id`, positive `BIGINT amount_minor`, nonblank `TEXT description`, optional `VARCHAR(100) category`, optional `VARCHAR(255) merchant`, calendar `DATE expense_date`, optional `TEXT notes`, and automatic timezone-aware `created_at`/`updated_at`. Check constraints protect positive money and nonblank descriptions. UUIDs default to `gen_random_uuid()`. Indexes cover date, category, merchant, and creation time. A PostgreSQL trigger updates `updated_at` on every row update.

All schema changes live in `backend/migrations/versions`. `backend/schema.sql` was removed to avoid a competing schema source. To apply/review:

```bash
docker compose up -d postgres
uv run --directory backend alembic upgrade head
uv run --directory backend alembic check
```

Alembic imports SQLAlchemy model metadata and the same Pydantic Settings `DATABASE_URL` used by the app. Online migrations use SQLAlchemy's async engine; `--sql` renders offline migration SQL without connecting.

Do not drop `postgres_data` to recover from an application error. Compose restart and Alembic upgrade preserve user records.
