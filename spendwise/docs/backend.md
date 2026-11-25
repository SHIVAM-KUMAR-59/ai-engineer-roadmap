# Backend

The FastAPI service is under `backend/app` and runs as `app.main:app`.

## Routes

| Method | Path | Behavior |
|---|---|---|
| `GET` | `/api/health` | Returns API/database availability; 503 when PostgreSQL is disconnected. |
| `POST` | `/api/expenses` | Create an expense; 201. |
| `GET` | `/api/expenses` | Filter, sort, and paginate expenses. |
| `GET` | `/api/expenses/summary` | Database-derived totals, category shares, count, and recent records. |
| `GET` | `/api/expenses/{uuid}` | Read one expense; 404 when missing. |
| `PATCH` | `/api/expenses/{uuid}` | Update supplied fields only; empty and null required-field updates are rejected. |
| `DELETE` | `/api/expenses/{uuid}` | Delete one record; 204 or 404. |
| `POST` | `/api/assistant/ask` | Return a validated data-backed assistant result. |
| `GET` | `/api/assistant/traces/{id}` | Inspect a stored trace. |
| `POST` | `/api/assistant/traces/{id}/replay` | Re-run its saved question against current data. |

Expense list parameters are `date_from`, `date_to`, `category`, `merchant`, `search`, `sort`, `order`, `page`, and `page_size`. Sort fields are allowlisted and page size is capped at 100. API errors do not return SQL, credentials, or Python exception details.

Run from repository root:

```bash
uv run --directory backend uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive OpenAPI: `http://localhost:8000/docs`.
