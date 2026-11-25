# Evaluation dataset and methodology

`eval/seed.py` generates exactly 300 records with a fixed seed (`261031`), integer-paise amounts, and calendar dates from 2026-05-01 through 2026-10-31. Evaluation time is fixed to 2026-10-31 and is supplied to the planner; it does not depend on the system clock.

`eval/questions.py` has 30 main cases and 10 separately listed held-out cases. Coverage includes overall/month/date/category/merchant totals, comparisons, top-N, threshold filtering, average monthly spend, category ranking, coffee synonym search, missing merchants, unsupported questions, and prompt injection. Gold operations are expressed as SQL-equivalent descriptions or explicit decline expectations.

Run the main set:

```bash
PYTHONPATH=backend:. uv run --project backend python eval/runner.py --output eval/reports/main.json
```

The main runner must be used to diagnose/fix deterministic parser behavior. Run `--include-heldout` exactly once as the final held-out scoring step after main-set improvements are complete; do not tune based on held-out outcomes. Reports store dataset seed/date/count and case-level expected/actual values.

This is an offline deterministic benchmark, not a paid Groq model evaluation. Groq token and cost columns are zero for this run and must not be represented as live model measurements.
