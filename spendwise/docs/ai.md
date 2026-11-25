# AI assistant

## Package boundary

`ai/spendwise_ai` is an installable package included by `backend/pyproject.toml`. It contains the intent planner, Groq client, Pydantic request/result contracts, and trace/replay code. It has no SQLAlchemy imports. FastAPI constructs `DatabaseExpenseTools` and injects it through the `ExpenseTools` protocol.

## Execution

- **With `GROQ_API_KEY`:** one Groq function/tool-call request selects `aggregate`, `top_expenses`, or `search_expenses` with a strict argument schema. Pydantic validates the arguments. The application invokes exactly one operation. A separate JSON-schema structured-output request may provide short wording; its wording may not add digits or currency symbols. Numeric results always come from the database adapter.
- **Without a key:** `deterministic_plan` handles common current/previous month, named month, explicit date range, category, merchant, top-N, amount threshold, average, category ranking, month comparison, and curated coffee-synonym questions. It declines unrecognized input.
- **Unsafe/unsupported input:** direct secret-seeking prompts return `cannot_answer`. The model cannot issue SQL or select a tool outside the named set.

The planner is bounded to one tool operation. Groq requests have a 15-second default timeout and retry a transient connection/429/5xx failure once. Database connections use PostgreSQL `statement_timeout=5000`. Retrieved evidence is capped at 100 rows internally and 20 records in API responses.

## Response contract

`AgentResponse` validates:

- `status`: `answered` or `cannot_answer`.
- `answer_value`: paise amount, count, label, and comparison values when applicable.
- `answer_text`: human-readable explanation with server-formatted numeric values.
- `queries_run`, `steps`, `tokens`, estimated `cost`, `latency_ms`, evidence records, and `trace_id`.

Provider usage fields supply prompt/completion tokens. Estimated cost uses configurable `GROQ_INPUT_COST_PER_MILLION` and `GROQ_OUTPUT_COST_PER_MILLION` prices. Defaults are $0.075 / $0.30 per million input/output tokens for the default model; estimates change if the model or rates change. Deterministic mode reports zero model tokens and cost.

## Semantic/fuzzy retrieval

The current coffee search expands the exact concept to `coffee`, `chai`, `cold brew`, `espresso`, and `latte` and performs parameterized case-insensitive matching on description, notes, and merchant. This meets the named coffee/chai/cold-brew cases. It does not create embeddings or use pgvector and will not discover arbitrary unseen synonyms. There is no Groq embedding endpoint in this design; adding general embedding search would require selecting and operating a local embedding model and adding vector storage.

## Traces and replay

Daily JSONL files under `TRACE_DIR` include the original question, model/configuration, validated tool arguments, operation names, steps, sanitized model response, token usage, estimated cost, latency, result, and error type. The API key, Authorization header, and database URL are never passed to trace serialization. `GET /api/assistant/traces/{trace_id}` reads a trace. `POST .../replay` runs its question again against current records; it does not recreate the historical database snapshot.

When the Groq key is absent, answers use deterministic intent rules. A malformed or unavailable Groq response falls back to a supported deterministic plan where possible; it never falls back to another LLM provider.
