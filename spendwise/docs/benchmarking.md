# Benchmarking

`eval/runner.py` compares the production deterministic intent planner against gold SQL-equivalent database operations on the same 300 seeded records. It scores answer status/value, numeric correctness (including comparison totals), operation/query selection, and supporting record identifiers. It also records baseline/agent latency, token count, estimated cost, and failure rate.

The SQL-equivalent baseline is computed from gold operations in memory so the standard benchmark has no database or Groq requirement. This is intentionally a deterministic capability benchmark, not a latency comparison against PostgreSQL. Its sub-millisecond Python latency should not be compared with production API latency.

Run:

```bash
PYTHONPATH=backend:. uv run --project backend python eval/runner.py --output eval/reports/main.json
```

The report is JSON and includes per-case detail for debugging. No metric is hardcoded; the runner computes each report from the seeded records. Paid-provider benchmarking requires a separate configured Groq run and is not currently included.
