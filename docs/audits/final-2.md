# Final Clean-Clone Audit Report (`final-2`)

Branch: `final-audit-2` (branched from `main` at `bcb40f4`, tagged `v2.0.0`)

## 1. Findings and Fixes

| Finding | Fix |
| --- | --- |
| `app/cache.py`: `get_json()` and `set_json()` did not catch Redis connection errors, so a Redis outage would crash `retrieve_kb()`. | Wrapped both calls in `try/except Exception`, incremented `self.errors`, logged a warning, and fell back to uncached retrieval. Added `test_optional_redis_cache_falls_back_when_redis_is_down` in `tests/test_phase5.py`. |
| `sentence_transformers` lacked a named optional requirements file. | Added `requirements-benchmark.txt`, updated `docs/retrieval_comparison.md` to explicitly state `intfloat/multilingual-e5-small` was used because local `all-MiniLM-L6-v2` weights were unavailable, and documented it in `README.md`. |
| `README.md` / `RESUME_FACTS.md` / `docs/design_note.md` needed explicit human-review counts and clear regression-check wording for `0.9833`. | Labelled `0.9833` explicitly as an offline regression check (mocked LLM — not live model quality), added exact commands next to every number, and recorded `0 / 120` golden labels reviewed and `0 / 20` hand-scored judge responses. |
| Missing walkthrough script. | Added `docs/demo_script.md` (2–3 minute click/run + narration script). |

## 2. Clean-Clone Audit Results

Clone path: `%TEMP%\deskmind-clean-clone` (cloned from local `final-audit-2`, removed after verification). Note: ran against the existing Python 3.10.11 environment rather than installing packages from PyPI into a fresh virtualenv.

```text
$ alembic upgrade head
Running upgrade  -> 0001_initial, initial schema
Running upgrade 0001_initial -> 0002_eval_runs, add eval_runs table
Running upgrade 0002_eval_runs -> 0003_human_review_queue, add human_review_queue table
(exit 0)

$ ruff format --check .
66 files already formatted
(exit 0)

$ ruff check .
All checks passed!
(exit 0)

$ vulture app tests scripts --min-confidence 80
(no output, exit 0)

$ deptry .
Scanning 26 files...
Success! No dependency issues found.
(exit 0)

$ python scripts/eval_gate.py --run-offline --report %TEMP%\clean_offline_eval.json
EVAL GATE PASSED: avg=0.9833, task1=0.9667, task2=1.0000
(exit 0)

$ pytest --cov=app --cov-report=term-missing --cov-fail-under=68
100 passed, 1 warning in 20.94s
Required test coverage of 68% reached. Total coverage: 80.77%
TOTAL 1217 234 81%
(exit 0)

$ python -m app.main --demo
[+] Demo execution completed successfully.
(exit 0)
```

## 3. Secret History, Env, and Numbers Verification

- **`.env` in full git history:** `NONE` (`git log --all --full-history --oneline -- .env`).
- **Full git blob scan** (every blob across all refs for `gsk_`, `AIza...`, `sk-...`, `AKIA...`, `gh[pousr]_...`, and 12-digit AWS account IDs; `gitleaks` missing): **`HITS: ZERO`**.
- **`.gitignore`:** `.gitignore:1:.env` confirmed via `git check-ignore -v .env`.
- **`.env.example` variable usage:** all 9 variables (`LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`, `DATABASE_URL`, `API_BASE_URL`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `REDIS_URL`) are actively referenced in `app/` or `docker-compose.yml`.
- **`GROQ_` in tracked files:** 0 hits in code/config/tests/README/`.env.example`; only 4 historical documentation mentions remain in `docs/audits/phase-0.md` and `docs/audits/final.md`.
- **Verified repo counts:** `tickets=500`, `accounts=50`, `kb=9`, `golden=120`, `reviewed=0`, `migrations=3`, `eval/live_eval_report.json`: `avg=0.784, t1=0.7278, t2=0.8403, passed=3/12`.
- **Retrieval benchmark:** cited numbers (`tfidf 0.7016/0.5403`, `embeddings 0.6452/0.4140`, `hybrid 0.6935/0.5511`) come from the earlier Phase 5 run of `python scripts/compare_retrieval.py` in this session; the repeat run in the clean clone was cancelled after hanging past 120s alongside concurrent pytest CPU load.

## 4. Not Verified (Missing Tools / Manual Inputs)

- Kubernetes `make kind-up` (`docker`, `kind`, `kubectl`, `make` not installed).
- Live Redis server (`redis-server` / `docker` not installed; fallback tested with fake raising client).
- `docker build` (`docker` not installed).
- `terraform fmt` / `validate` (`terraform` not installed; `apply` not run).
- `gitleaks` binary (used Python full-history blob regex scan instead).
- Human-verified golden labels (`0 / 120` reviewed) and LLM-judge agreement (`0 / 20` hand-scored).
