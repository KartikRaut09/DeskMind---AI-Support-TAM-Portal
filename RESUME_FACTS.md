# Resume Facts — DeskMind v2 (Measured Only)

Every line below is backed by a real file or command executed in this repository. Do not quote metrics that lack a verified source.

| Fact | Value | Command / Proof |
| --- | --- | --- |
| Offline automated tests | **100 passed** (0 failed) | `pytest --cov=app --cov-report=term-missing --cov-fail-under=68` (`docs/audits/final-2.md`) |
| Test coverage (`app/`) | **80.77%** (1217 stmts, 234 miss; up from 67% baseline) | `pytest --cov=app --cov-report=term-missing --cov-fail-under=68` (`docs/audits/final-2.md`) |
| Live eval baseline (prior Groq run) | **0.7840** avg (`Task 1: 0.7278`, `Task 2: 0.8403`, 3/12 passed) | `eval/live_eval_report.json` |
| Offline regression check (**mocked LLM — not live model quality**) | **0.9833** avg (`Task 1: 0.9667`, `Task 2: 1.0000`) | `python scripts/eval_gate.py --run-offline --report eval/offline_eval_report.json` |
| Retrieval benchmark (124 queries, benchmark-only `intfloat/multilingual-e5-small`) | TF-IDF `R@3 0.7016 / MRR@3 0.5403`; Embeddings `0.6452 / 0.4140`; Hybrid `0.6935 / 0.5511` | `pip install -r requirements-benchmark.txt && python scripts/compare_retrieval.py` (`docs/retrieval_comparison.md`) |
| Synthetic corpus size | 500 tickets, 50 accounts, 9 Markdown KB manuals | `data/tickets.json`, `data/accounts.json`, `knowledge-base/` |
| Drafted golden eval set | 120 tickets (**0 / 120 human-reviewed** — do not claim human-verified F1) | `eval/golden/tickets_labeled.jsonl` |
| LLM-judge calibration | **0 / 20** human-scored samples supplied | `app/eval/judge.py` |
| FastAPI endpoints implemented & tested | 5 (`GET /health`, `GET /metrics`, `POST /triage`, `GET /account-health/{account_id}`, `GET /graph/product/{product}`) | `app/api/main.py`, `tests/test_api.py`, `tests/test_observability.py` |
| Alembic migrations | 3 (`0001_initial`, `0002_eval_runs`, `0003_human_review_queue`) | `alembic/versions/` |
| Live static Web UI URL | https://desk-mind-ai-support-tam-portal-ezu.vercel.app/ | `index.html`, `vercel.json` |

## Not Verified (Do Not Claim on Resume Until Run)

- Live AWS App Runner / RDS deployment (Terraform code written; not applied).
- Docker build / Compose, Kubernetes `kind`, live Redis, and `gitleaks` (`docker`, `terraform`, `kind`, `kubectl`, `make`, `redis-server`, `gitleaks` not installed locally).
- Human-verified golden-set precision/recall/F1 (`0 / 120` reviewed) and LLM-judge agreement (`0 / 20` hand-scored).
- Live API latency numbers (p50/p95).
