# Phase 1 Audit Report – Service Layer (API, Database, Docker)

Branch: `phase-1-service` (branched from `phase-0-baseline` at `7e4d5db`)

## 1. Inventory

- Added: `app/api/__init__.py`, `app/api/main.py`, `app/db/__init__.py`, `app/db/models.py`, `app/db/session.py`, `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/0001_initial.py`, `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `tests/test_api.py`, `docs/audits/phase-1.md`
- Modified: `app/config.py`, `app/main.py`, `app/streamlit_app.py`, `requirements.txt`, `pyproject.toml`, `.env.example`, `README.md`

## 2. Findings and Fixes

| Finding | Fix |
| --- | --- |
| `alembic.ini` missing `qualname` under `[logger_sqlalchemy]` / `[logger_alembic]` caused `KeyError: 'qualname'` during `command.upgrade()` | Added `qualname = sqlalchemy.engine` and `qualname = alembic`, plus `path_separator = os` to remove the deprecation warning. |
| `ruff` treated local `alembic/` folder as first-party during import sorting (`I001`) | Added `known-third-party = ["alembic"]` under `[tool.ruff.lint.isort]` in `pyproject.toml`. |
| `deptry` flagged `DEP002` for runtime CLI/driver packages (`uvicorn`, `alembic`, `psycopg2-binary`) not imported directly in `app/` | Documented a single-line reason and ignored those three in `[tool.deptry.per_rule_ignores]`. |
| Streamlit duplicated triage/account-health calls and mock LLM functions | Rewrote `app/streamlit_app.py` to call `GET /health`, `POST /triage`, and `GET /account-health/{account_id}` via `httpx` exclusively; reused `mock_task1_llm`/`mock_task2_llm` from `app/main.py` inside `app/api/main.py`. |
| `README.md` accidental replacement of `LLM Inference` table row during edit | Restored `LLM Inference` row above `API Endpoints`. |

## 3. Extra Phase 1 Checks

- Endpoints: `GET /health` (200 & 503), `POST /triage` (200, 422, `demo=true`), `GET /account-health/{account_id}` (200, 404, `demo=true`) — all implemented and tested in `tests/test_api.py`.
- Models & Migration: `TicketRecord`, `TriageRecord`, `AccountBriefRecord` created via `alembic/versions/0001_initial.py`; upgrade and downgrade tested against a temporary SQLite DB in `tests/test_api.py`.
- Streamlit decoupling check: `Select-String -Path app\streamlit_app.py -Pattern 'triage_ticket|summarize_account_health|mock_task|_call_openai'` returned **0 matches**.
- Docker: `Dockerfile` (multi-stage, non-root `deskmind` user, `HEALTHCHECK` against `/health`, runs `alembic upgrade head && uvicorn ...`) and `docker-compose.yml` (`db` Postgres 16 + `api` with `service_healthy` dependency). **Not live-tested**: `docker` is not installed on this machine, so `docker compose up --build` could not be executed here.

## 4. Final Check Outputs

```text
$ ruff format --check .
37 files already formatted
(exit 0)

$ ruff check .
All checks passed!
(exit 0)

$ vulture app tests --min-confidence 80
(no output, exit 0)

$ deptry .
Scanning 16 files...
Success! No dependency issues found.
(exit 0)

$ pytest --cov=app --cov-report=term-missing
80 passed, 1 warning in 18.28s
TOTAL 872 236 73%
(exit 0)
```

| Module | Stmts | Miss | Cover |
| --- | ---: | ---: | ---: |
| `app/account_health.py` | 138 | 21 | 85% |
| `app/api/main.py` | 41 | 1 | 98% |
| `app/config.py` | 8 | 0 | 100% |
| `app/data.py` | 38 | 9 | 76% |
| `app/db/models.py` | 40 | 0 | 100% |
| `app/db/session.py` | 13 | 4 | 69% |
| `app/evaluation.py` | 228 | 22 | 90% |
| `app/main.py` | 53 | 41 | 23% |
| `app/retrieval.py` | 61 | 1 | 98% |
| `app/routing.py` | 11 | 0 | 100% |
| `app/schemas.py` | 52 | 0 | 100% |
| `app/streamlit_app.py` | 115 | 115 | 0% |
| `app/triage.py` | 74 | 22 | 70% |
| **TOTAL** | **872** | **236** | **73%** |

- Secret scan (regex across tracked files excluding `.env`): **0 actual secrets** (only the doc reference line in `docs/audits/phase-0.md`).
