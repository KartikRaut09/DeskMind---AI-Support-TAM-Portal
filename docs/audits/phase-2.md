# Phase 2 Audit Report – CI/CD with Evaluation Gate

Branch: `phase-2-cicd` (branched from `phase-1-service` at `1d4a470`)

## 1. Inventory

- Added: `.github/workflows/ci.yml`, `eval/thresholds.json`, `scripts/eval_gate.py`, `tests/test_eval_gate.py`, `docs/audits/phase-2.md`
- Modified: `README.md`

## 2. Findings and Fixes

| Finding | Fix |
| --- | --- |
| `scripts/eval_gate.py` triggered 4 `E402` lint errors from `app.*` imports after `sys.path.insert` | Moved `app.*` imports inside `_offline_task1_runner`, `_offline_task2_runner`, and `main()` so zero `per-file-ignores` are needed. |
| Offline stub for `TKT-10002` referenced section `Common Integration Errors` (TF-IDF score `0.1487`), while real top-1 chunk was `Snowflake Integration: Common Issues` (score `0.2117`) | Updated stub section to the real top-1 match; kept `T1-04` untouched (`TKT-10008` real TF-IDF max score is `0.1863 < 0.20`, so offline average is honestly `0.9833` / task1 `0.9667` / task2 `1.0000`). |
| `eval/thresholds.json` verified against Phase 0 baseline in `docs/audits/phase-0.md` | Exact match: `min_average_score=0.784`, `min_task1_average_score=0.7278`, `min_task2_average_score=0.8403`, `critical_cases={"T1-06": 0.8, "T2-04": 1.0, "T2-06": 1.0}`. |

## 3. Extra Phase 2 Checks

- No secrets in `.github/workflows/ci.yml`; offline evaluation runs with deterministic local stubs and zero network/API calls.
- CI coverage gate set to `--cov-fail-under=68` matching the Phase 0 baseline.
- Failing-gate proof run locally (cannot open/delete remote PR branch without GitHub push permission):
  - `python scripts/eval_gate.py --report $env:TEMP\bad_eval.json` → exit code `1` (`EVAL GATE FAILED`).
  - `python scripts/eval_gate.py --report eval/live_eval_report.json` → exit code `0` (`avg=0.7840, task1=0.7278, task2=0.8403`).
  - `python scripts/eval_gate.py --run-offline --report $env:TEMP\deskmind_offline.json` → exit code `0` (`avg=0.9833, task1=0.9667, task2=1.0000`).
- Docker build step in `.github/workflows/ci.yml` was not executed locally (`docker` is not installed on this machine).

## 4. Final Check Outputs

```text
$ ruff format --check .
40 files already formatted
(exit 0)

$ ruff check .
All checks passed!
(exit 0)

$ vulture app tests scripts --min-confidence 80
(no output, exit 0)

$ deptry .
Scanning 17 files...
Success! No dependency issues found.
(exit 0)

$ pytest --cov=app --cov-report=term-missing --cov-fail-under=68
86 passed, 1 warning in 16.21s
Required test coverage of 68% reached. Total coverage: 73.62%
(exit 0)
```
