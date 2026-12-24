# Phase 4 Audit Report – Stronger Evaluation

Branch: `phase-4-eval` (branched from `phase-3-aws` at `82b84fd`)

## 1. Inventory

- Added: `eval/golden/tickets_labeled.jsonl` (120 rows, all marked `"review_status": "needs human review"`), `app/eval/__init__.py`, `app/eval/metrics.py`, `app/eval/judge.py`, `alembic/versions/0002_eval_runs.py`, `scripts/run_eval_report.py`, `eval/reports/latest.md`, `tests/test_eval_metrics.py`, `docs/audits/phase-4.md`
- Modified: `app/db/models.py` (`EvalRunRecord`), `tests/test_api.py` (table check includes `eval_runs`), `.gitignore` (`*.db`)

## 2. Findings and Fixes

| Finding | Fix |
| --- | --- |
| Blank line before `from alembic import op` in `alembic/versions/0002_eval_runs.py` triggered `I001` | Fixed with `ruff check --fix`. |
| Initial `eval/reports/latest.md` used `mode = offline` when echoing golden labels without `--predictions`, which could be misread as real model F1 | Renamed mode to `offline_echo_sanity_check` when `--predictions` is omitted. |

## 3. Extra Phase 4 Checks

- Every metric function (`compute_classification_metrics`, `evaluate_golden_predictions`, `summarize_repeated_runs`, `render_markdown_report`) and judge function (`score_response_with_judge`, `compare_judge_with_human`) is used by `scripts/run_eval_report.py` and tested with hand-computed values in `tests/test_eval_metrics.py`.
- All 120 golden tickets remain marked `"needs human review"` — **no human verification is claimed**.
- `eval/thresholds.json` was left anchored to the measured Phase 0 live baseline; update thresholds only after running live predictions against human-verified golden labels and supplying 20 human-scored responses for judge calibration.

## 4. Final Check Outputs

```text
$ ruff format --check .
50 files already formatted
(exit 0)

$ ruff check .
All checks passed!
(exit 0)

$ vulture app tests scripts --min-confidence 80
(no output, exit 0)

$ deptry .
Scanning 21 files...
Success! No dependency issues found.
(exit 0)

$ pytest --cov=app --cov-report=term-missing --cov-fail-under=68
91 passed, 1 warning in 15.92s
Required test coverage of 68% reached. Total coverage: 75.60%
(exit 0)

$ python scripts/run_eval_report.py --offline --runs 3 --out eval/reports/latest.md
Wrote eval\reports\latest.md (runs=3, mean=0.9833, std=0.0000)
(exit 0)
```
