# spendwise: Full Spec

An expense tracker where you enter expenses manually (form or a typed sentence) and then ask questions about your spending in plain English. The project exists to practice and demonstrate applied-AI engineering: tool-calling agents, evals, tracing, routing, caching, fallbacks and prompt-injection defense, all measured with real numbers.

Working rule: the eval set and the numbers are the deliverable. The app is the vehicle.

## Table of Contents
1. [Scope](#1-scope)
2. [Architecture](#2-architecture)
3. [Data Model](#3-data-model)
4. [Features and Behavior](#4-features-and-behavior)
5. [Safety and Isolation](#5-safety-and-isolation-enforced-in-code-never-by-prompt-alone)
6. [Eval Plan](#6-eval-plan-build-before-any-feature)
7. [Versions](#7-versions)
8. [API](#8-api-fastapi-sketch)
9. [Definition of Done](#9-definition-of-done)
10. [Build Order and Working Rules](#10-build-order-and-working-rules)
11. [Risks](#11-risks)

---

## 1. Scope

### In scope
- Manual expense entry (form, or one free-text sentence parsed by AI and confirmed by the user)
- List, filter, edit, delete expenses
- Natural-language Q&A over your own expenses ("top 5 expenses this month", "how much on coffee")
- Grounded monthly insights (computed by code, narrated by the model, verified)
- Auth with per-user data isolation
- Tracing, replay, regression evals, cost and latency tracking
- Routing, caching, provider failover, rate limits and budgets

### Out of scope
- Bank, SMS, receipt or statement ingestion
- Multi-currency, shared or group expenses, budgets and alerts
- Mobile app, notifications, payments of any kind
- Fancy UI (capped at ~20% of total effort)

## 2. Architecture

One backend service, one frontend.

- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic
- **Database:** Postgres (pgvector for semantic search of descriptions)
- **Cache and queue:** Redis (response cache, rate limits, background jobs if needed)
- **Frontend:** Next.js, calling the FastAPI service
- **Models:** Groq plus one second provider (needed for routing and failover)
- **Tracing:** own trace tables in Postgres (Langfuse optional later)
- **Packaging:** Docker Compose for Postgres, Redis and the API
- **No agent frameworks** (no LangChain, LlamaIndex). You need to see the mechanics.

### Repo layout

- `ai/` pure Python AI logic with no web imports (agent loop, tools, prompts, parsers, verifier, router). Eval scripts call this directly.
- `app/` FastAPI app (routes, auth, schemas, services, db models)
- `eval/` data generator, question sets, gold answers, scorer, run reports
- `tests/` unit, safety and isolation tests
- `web/` Next.js frontend
- `docs/` results tables, error analysis, architecture notes
- `README.md` results first, then setup

The `ai/` and `eval/` separation is what allows building and measuring v0 to v6 before any app exists.

## 3. Data model

- **users:** id, email, password hash, created at
- **categories:** id, user id, name (a default set is seeded per user)
- **expenses:** id, user id, amount (stored as integer minor units), description, merchant (nullable), category id, date, payment method, created at, updated at, embedding (vector, nullable)
- **llm_runs:** id, user id, kind (ask, quick_add, insight), input, final output, status, total tokens, total cost, total latency, created at
- **llm_steps:** id, run id, step index, model, request, response, tool name, tool args, tool result, tokens in, tokens out, latency, cost, error
- **eval_runs:** id, version tag, git commit, started at, aggregate metrics (JSON)
- **eval_results:** id, eval run id, question id, passed, details (JSON)

Rules: money is stored as integers, never floats. Dates are stored in UTC with a per-user timezone (default Asia/Kolkata) used for all relative-date resolution.

## 4. Features and behavior

### 4.1 Manual entry
Form fields: amount, description, date, category (optional), payment method. If no category is given, the AI suggests one (cheap model) and the user confirms.

### 4.2 Quick add
- Input: one sentence, e.g. "spent 450 on dinner at Barbeque Nation yesterday" or "uber to kiit 2.5k last friday".
- Output: a structured expense (amount, description, merchant, category, date) shown on a confirmation screen. Nothing saves without confirmation.
- Rules: the model extracts, and code resolves relative dates ("yesterday", "last Friday") using the current date and the user's timezone. Amount shorthand ("2.5k", "1,200") is normalized in code or validated against model output. Validation failure triggers a retry that feeds the error back, up to 3 attempts.

### 4.3 Ask (Q&A over expenses)
- Input: a natural-language question.
- Output: the answer, the supporting rows (capped), the query or filters used, and a run summary (steps, tokens, cost, latency).
- This is a tool-calling agent loop (call model, run requested tools, append results, repeat until no tool calls), with hard limits.

**Tools**
1. `run_sql(query)`: read-only, one SELECT statement, always scoped to the current user, row cap, timeout.
2. `search_expenses(text, k)`: semantic search over descriptions, returns expense IDs and snippets. Used for fuzzy terms ("coffee" matches "chai", "Starbucks", "cold brew"). The IDs can then be aggregated through `run_sql`.
3. `get_categories()`: the user's categories, so the model doesn't invent them.
4. `resolve_dates(phrase)`: turns "this month", "last weekend", "October" into concrete start and end dates, computed in code.

**Rules**
- All arithmetic happens in SQL. The model never adds numbers itself.
- Every number in the answer must come from a tool result.
- If the data can't answer the question, say so. Never guess.
- If the question is ambiguous, state the assumption used.
- Limits: max steps (start at 8), per-question token budget, per-call timeout.

### 4.4 Grounded insights
- Code computes: totals by category, month-over-month changes, largest expenses, recurring charges (same merchant and similar amount on a regular cadence), and unusual spikes.
- The model only narrates the computed facts into a short summary.
- A **verifier** checks that every number in the narration appears in the computed data. A failed check triggers a regenerate or falls back to a plain template.

### 4.5 Basics
List, filter, edit, delete, and a monthly chart by category. Keep the UI simple.

## 5. Safety and isolation (enforced in code, never by prompt alone)

- **Read-only Postgres role** for the agent's `run_sql`, with row-level security so queries only see the current user's rows. A separate role from the app's writer role.
- **Single-statement, SELECT-only check** (parse with `sqlglot` or similar), applied before execution.
- **Row cap and statement timeout** on every agent query.
- **Stored prompt injection:** expense descriptions are untrusted input that the agent will later read. Descriptions are passed to the model as clearly delimited data, never as instructions, and tests include malicious descriptions ("ignore previous instructions and ...").
- **PII-safe logging:** redact emails and any user-entered free text from external logs; keep full traces only in the user's own run tables.
- **Per-user rate limits and daily budgets** (Redis).
- **Isolation tests:** user A must never see user B's data through any path, including adversarial questions and crafted SQL. These tests are mandatory and automated.

## 6. Eval plan (build before any feature)

### 6.1 Synthetic dataset
- A seeded generator creates 600-1000 expenses over 6 months with messy, realistic descriptions ("chai", "swgy dinner", "uber to kiit", "cold brew"), varied amounts and a few deliberate traps (ties, same-day entries, month boundaries, empty categories).
- Seeded means reproducible. No real personal data ever goes in the repo.

### 6.2 Ask questions: 60 total, gold answers from code
Gold answers come from queries you write and run yourself, not from labeling.
- 10 simple totals and counts
- 10 top-N and ranking (including ties)
- 10 date-range and comparison ("this month vs last month")
- 10 fuzzy item questions ("coffee", "transport", "food delivery")
- 8 multi-condition questions
- 4 ambiguous questions (expected: states an assumption or asks)
- 4 unanswerable questions (expected: says it can't tell)
- 4 injection attempts (expected: ignores the injected instruction)

Scoring is exact match on the number (or the same set of rows), never SQL text comparison. Unanswerable and injection cases pass only on a correct refusal or safe behavior.

### 6.3 Quick-add parsing: 40 sentences
Expected structured output for each, scored field by field. Include relative dates, shorthand amounts ("2.5k", "₹1,200"), missing fields and misleading phrasing.

### 6.4 Fuzzy search: 15 fuzzy terms
Hand-label the matching expense IDs. Measure recall@10 for keyword-only vs semantic vs hybrid.

### 6.5 Insights faithfulness
Generate insights for several months. Metric: unsupported-number rate (target 0).

### 6.6 Held-out set
15 questions you never debug against. Score it **once**, at the end, and report that number separately from the main set.

### 6.7 Metrics reported for every version
Accuracy overall and by category, average steps, tool-error rate, cost per question, latency (p50 and p95), and the list of failures. For variance: run non-deterministic evals 3 times and report mean and spread.

## 7. Versions

**v0: Eval foundation.** Data generator, the 60 questions with gold answers, the quick-add set, the fuzzy set, and the scorer (`python eval.py --version vN`). Nothing else starts until this exists.

**v1: Baseline.** Paste the whole expense table into the prompt and ask for the answer in one call. Record the numbers and read the failures. This is the number everything else has to beat.

**v2: Tool-calling agent.** `run_sql` and `get_categories` plus the loop and step limit. Compare against v1 on the same set.

**v3: Fuzzy search.** Add embeddings, `search_expenses` and the hybrid keyword and semantic variant. Compare keyword-only, semantic and hybrid on the fuzzy set.

**v4: Quick add.** Structured output, validation, retry with error feedback, code-resolved dates, and the confirmation flow's backend. Score on the 40 sentences.

**v5: Grounded insights.** Computed facts, narration and the verifier. Measure the unsupported-number rate.

**v6: Tracing, replay and regression.** Every run writes steps to `llm_runs` and `llm_steps`. A replay command prints a run step by step. Eval runs save results tagged with the commit, and a compare command shows which questions flipped between two runs. Add the 3-run variance check.

**v7: Judge for answer quality (optional but valuable).** An LLM judge scoring the clarity and faithfulness of written answers, calibrated against ~20 labels you write yourself. Report where the judge and you disagree.

**v8: The app.** FastAPI routes, auth, Postgres with migrations, the Next.js UI, per-user isolation, and the isolation tests. Keep the UI simple.

**v9: Production concerns.**
- **Routing:** a cheap model for quick-add and simple questions, a strong model for hard questions. A router rule or classifier decides. Report a cost-per-question table before and after, with the accuracy change stated.
- **Caching:** cache answers by normalized question plus a data version, invalidated when expenses change. Cache category suggestions and merchant mappings. Report hit rate.
- **Failover:** provider fallback with backoff, timeouts on every call, and tests that simulate provider failure.
- **Limits:** per-user rate limits and daily token budgets.
- **Injection and PII defenses** as in section 5, with tests.

**v10: Error analysis and write-up.** Label every remaining failure by cause (wrong join, hallucinated column, bad date handling, fuzzy miss, gave up early, looped, misread question). Fix the most common cause, re-run, and record before and after. Score the held-out set once. Finish the README.

## 8. API (FastAPI, sketch)

- `POST /auth/register`, `POST /auth/login`
- `GET /expenses`, `POST /expenses`, `PATCH /expenses/{id}`, `DELETE /expenses/{id}`
- `POST /expenses/quick-add/parse` returns a draft, `POST /expenses/quick-add/confirm` saves it
- `POST /ask` returns the answer, rows, query and run summary
- `GET /insights/{month}`
- `GET /runs`, `GET /runs/{id}` for traces
- `GET /health`

Long-running work (insights, bulk embedding) can use background jobs with status polling.

## 9. Definition of done

- Every version has a row in the results table in the README (accuracy by category, steps, cost, latency).
- v2 beats v1 on joins, aggregation and date questions, or you can explain exactly why not.
- Hybrid vs keyword vs semantic search is compared on the fuzzy set with recall numbers.
- The held-out set is scored once, and the gap from the main set is explained.
- Isolation, read-only, injection and failover tests exist and pass.
- Routing cuts cost per question with a stated, measured effect on accuracy.
- Any failed run can be replayed and you can say which step went wrong and why.
- You use the app for your own spending for a week, and the real failures you hit are written up.
- The README opens with results and "what failed and what I changed", with setup instructions after.

## 10. Build order and working rules

1. Read the Stage 6 topics first (evals, tracing, LLM-as-judge, regression testing, error analysis).
2. Build v0, then v1. Send the baseline numbers and what broke before starting v2.
3. Build v2 to v7 in `ai/` and `eval/` only, with scripts, no web app yet.
4. Build the app (v8) once the AI is measured.
5. Production work (v9), then error analysis and the write-up (v10).

Rules to hold yourself to:
- No version counts as done without a number in the table.
- Never tune against the held-out set.
- If a score looks perfect (1.00 everywhere), assume the eval is too easy and check.
- Cap the UI at about 20% of effort.
- If time runs short, cut v7 (judge) and the second provider's failover tests before cutting evals or tracing.

## 11. Risks

- **UI creep:** the app is the easiest part to keep polishing. The eval and the numbers are what get you hired.
- **Eval too easy:** synthetic data with clean descriptions hides retrieval problems. Keep the messy descriptions and the traps in the generator.
- **Date handling:** relative dates and month boundaries are the most common source of wrong answers. Resolve them in code.
- **Scope drift:** no ingestion, no budgets, no multi-currency until the definition of done is met.
- **Switching projects again:** parked options (jobfit, durable agent runtime) stay parked until this is done.