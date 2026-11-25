# Security model and limitations

## Data and SQL

- Expense writes are performed only by CRUD API routes after Pydantic validation.
- Assistant model outputs are never executed as SQL. It can request only `aggregate`, `top_expenses`, or `search_expenses`; backend code constructs parameterized SQLAlchemy `SELECT` statements.
- Sort columns, tool names, dates, filters, page sizes, and top-N limits are constrained. PostgreSQL sessions use a five-second statement timeout.
- SQL injection tests verify hostile search text remains a bound parameter. Since arbitrary SQL is not supported, multi-statement SQL, modifying statements, DDL, and table selection cannot be expressed in the tool protocol.
- The backend database role remains the app's normal CRUD role. There is no dedicated AI read-only role because AI does not connect with SQL or issue SQL. Keep Groq API calls and credential-bearing env configuration out of traces/logging.

## Prompt and provider handling

- Direct secret-seeking and instruction-override patterns are declined before Groq or tool execution.
- Provider tool arguments are parsed into Pydantic types and checked against an allowlist. Malformed outputs return a safe cannot-answer/fallback result.
- Groq tool selection and strict JSON-schema wording are separate requests, with a bounded retry, timeout, one database operation, and row/result caps.
- The LLM does not author numeric answers; money and record evidence come from SQL results and response fields are revalidated.

## Local app and traces

This is intentionally single-user with no authentication, CSRF boundary, or user isolation. It binds to localhost in documented commands and should not be exposed to a public network. CORS is restricted to configured origins. `.env`, `.env.local`, traces, virtualenvs, `node_modules`, and build artifacts are ignored by Git.

Traces store questions, validated operations, provider model responses, and answer evidence. They omit API keys and database URLs, but questions and expense details may still be sensitive personal data. Keep `TRACE_DIR` private and remove traces through normal local file management when no longer needed.

## Known limitations

- No auth/multi-user support; no model-generated SQL; no general embeddings or pgvector similarity search.
- Prompt-injection defenses cover direct secret-seeking patterns and strict tool boundaries; they are not a guarantee against every adversarial wording.
- Groq tool/structured output, external cost rates, and account limits depend on provider state.
