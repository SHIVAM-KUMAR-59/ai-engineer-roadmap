# Engineering decisions

| Decision | Rationale |
|---|---|
| Integer paise in storage and API | Avoids floating-point rounding for money. `₹249.50` is `24950`. |
| PostgreSQL `DATE` for expense dates | A transaction date is a calendar date, not an instant in a timezone. |
| Alembic is the sole schema authority | Prevents runtime metadata creation and duplicate hand-maintained SQL schemas. |
| AI is an installable local package | The API injects a narrow tool protocol; the planner has no direct model/database credentials. |
| Fixed database tools instead of generated SQL | Common analytics stay auditable, parameterized, and bounded; no read-only SQL role is needed for the model because it cannot issue SQL. |
| Groq Chat Completions only | Keeps one LLM provider. Tool selection and strict structured output run in separate requests because Groq's structured-output mode does not support tool use in the same request. |
| Deterministic local mode | Developers can create/read/ask supported queries without a paid key; unsupported phrasings are declined. |
| Explicit coffee synonym mapping | Supports the documented chai/cold-brew example without adding a second embedding provider or vector service. This is intentionally limited and is not a general embedding system. |
| Local JSONL traces | Keeps the app small and makes debugging/replay inspectable; traces contain no Authorization header or database URL. |
| No mandatory pgvector column | The implemented retrieval is lexical with curated synonyms; vectors would add model downloads and migration burden without improving the supported lookup set. |

Groq API behavior is based on its [structured output documentation](https://console.groq.com/docs/structured-outputs) and [tool-use documentation](https://console.groq.com/docs/tool-use/local-tool-calling). Pricing is configurable because provider prices can change; code defaults reflect the configured default model's published rates at implementation time.
