<div align="center">

# DeskMind v2

### Production-Style AI Support Triage & Account-Health Intelligence Service

*Constrained LLM reasoning paired with deterministic Python guardrails, a LangGraph workflow, NetworkX knowledge graph, SQL persistence, CI evaluation gating, Prometheus observability, and cloud/Kubernetes deployment manifests.*

[![CI](https://github.com/KartikRaut09/DeskMind---AI-Support-TAM-Portal/actions/workflows/ci.yml/badge.svg)](https://github.com/KartikRaut09/DeskMind---AI-Support-TAM-Portal/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](app/api/main.py)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-1C3C3C)](app/workflow.py)
[![Tests](https://img.shields.io/badge/Tests-100%20Passed-brightgreen?logo=pytest)](tests/)
[![Coverage](https://img.shields.io/badge/Coverage-80.77%25-brightgreen)](docs/audits/final-2.md)
[![Live Demo](https://img.shields.io/badge/Live%20Static%20UI-Vercel-000000?logo=vercel&logoColor=white)](https://desk-mind-ai-support-tam-portal-ezu.vercel.app/)

[Architecture](#architecture) • [Quick Start](#quick-start) • [Measured Results](#measured-results) • [Decisions & Trade-offs](#decisions--trade-offs) • [API Reference](#api-reference) • [Deployment](#deployment--observability)

</div>

---

> **Dataset Notice:** All 500 tickets, 50 customer accounts, and 9 Markdown knowledge-base manuals in this repository are synthetic.

## Overview

**DeskMind v2** turns raw B2B SaaS support tickets and account telemetry into validated, auditable operational outputs through a single FastAPI service:

1. **Intelligent Ticket Triage (`POST /triage`):** Runs a 6-node **LangGraph `StateGraph`** that normalizes input, retrieves KB chunks via TF-IDF (with optional SHA-256 Redis caching), calls any OpenAI-compatible LLM (`LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`; default Google Gemini `gemini-3.6-flash`), independently re-verifies KB citations, applies deterministic SLA routing, and queues risky outputs (`P1` or failed KB grounding) into `human_review_queue`.
2. **TAM Account-Health Briefs (`GET /account-health/{account_id}`):** Joins tickets strictly by exact `account_id` over a fixed 90-day window (`2026-05-22`), aggregates deterministic churn/health signals, and enforces **verbatim substring verification** on every ticket-backed `evidence_quote`.
3. **Knowledge Graph Queries (`GET /graph/product/{product}`):** Exposes a NetworkX `MultiDiGraph` connecting `Account`, `Ticket`, `Product`, `KBSection`, and `Team` nodes to answer blast-radius and documentation lookups.

---

## Architecture

### System Overview

```mermaid
flowchart LR
    UI["Streamlit Portal (httpx)"] --> API["FastAPI Service (app/api/main.py)"]
    CLIENT["REST Clients / Swagger UI"] --> API
    API --> MW["Middleware: JSON Logs + X-Request-ID + Prometheus /metrics"]
    API --> LG["LangGraph Triage Workflow (app/workflow.py)"]
    LG --> RET["TF-IDF Retrieval (app/retrieval.py)"]
    RET -.-> REDIS["Optional Redis Cache (app/cache.py)"]
    LG --> LLM["OpenAI-Compatible LLM (LLM_MODEL)"]
    LG --> DB["SQLAlchemy 2.0 + Alembic (PostgreSQL / SQLite)"]
    API --> AH["Account Health Briefs (app/account_health.py)"]
    AH --> DB
    API --> KG["NetworkX Knowledge Graph (app/graph.py)"]
```

### LangGraph Triage Pipeline (`app/workflow.py`)

```mermaid
flowchart LR
    S(["TicketInput"]) --> N1["normalize"]
    N1 --> N2["retrieve (top-3 KB)"]
    N2 --> N3["triage (LLM JSON)"]
    N3 --> N4["ground_check (score >= 0.20)"]
    N4 --> N5["route (SLA rules)"]
    N5 --> N6["review_gate"]
    N6 -->|P1 or grounding failed| Q[("human_review_queue")]
    N6 --> R(["TriageResult"])
```

- **Checkpointer:** `MemorySaver` enables state inspection and resumption by `thread_id`.
- **Database tables** (3 Alembic migrations: `0001_initial`, `0002_eval_runs`, `0003_human_review_queue`): `tickets`, `triage_results`, `account_briefs`, `eval_runs`, `human_review_queue`.

---

## Decisions & Trade-offs

| Decision | Why | Evidence |
| --- | --- | --- |
| **Keep TF-IDF over embeddings/hybrid** | On 124 offline queries with `intfloat/multilingual-e5-small` (selected because local `all-MiniLM-L6-v2` weights were unavailable), `hybrid` gained only **`+0.0108` MRR@3** (`0.5511` vs `0.5403`) while scoring lower on **Recall@3** (`0.6935` vs `0.7016`). Avoiding `sentence-transformers` + PyTorch keeps ~2 GB out of runtime/Docker; it lives exclusively in [`requirements-benchmark.txt`](requirements-benchmark.txt). | [`docs/retrieval_comparison.md`](docs/retrieval_comparison.md) |
| **Plain-Python guardrails, not LLM self-checks** | Pydantic v2 validation (`extra="forbid"`), KB score thresholding (`>= 0.20`), SLA routing precedence (`P1 / Data Loss → Specialized → Security → Product`), and verbatim quote checks cannot be prompt-injected or hallucinated when enforced outside the model. | [`app/triage.py`](app/triage.py), [`app/routing.py`](app/routing.py), [`app/account_health.py`](app/account_health.py) |
| **Human-review queue over silent failures** | When the LLM claims `known_issue=True` without a verified top-3 chunk—or flags `P1`—`review_gate` persists a `pending` row to `human_review_queue` instead of passing risky output silently. | [`app/workflow.py`](app/workflow.py), [`tests/test_phase5.py`](tests/test_phase5.py) |
| **Graceful Redis degradation** | `OptionalRedisCache` is a no-op when `REDIS_URL` is blank, and catches connection errors with a warning log so a Redis outage falls back to uncached TF-IDF instead of failing requests. | [`app/cache.py`](app/cache.py) |
| **App Runner over ECS Fargate** | Terraform targets AWS App Runner + `db.t4g.micro` RDS PostgreSQL to avoid the fixed ~$16–$22/month Application Load Balancer cost of ECS Fargate. | [`infra/main.tf`](infra/main.tf), [`docs/deploy.md`](docs/deploy.md) |
| **Single execution path for UI** | Streamlit calls the FastAPI endpoints via `httpx` rather than importing pipeline functions directly—eliminating logic drift between UI and API. | [`app/streamlit_app.py`](app/streamlit_app.py) |

---

## Measured Results

Every number below comes from a real file or command executed in this repository.

| Metric | Value | Source Command / File |
| --- | --- | --- |
| **Live baseline eval** *(prior Groq `llama-3.3-70b-versatile` run)* | **0.7840** avg (`T1: 0.7278`, `T2: 0.8403`, **3/12** passed) | [`eval/live_eval_report.json`](eval/live_eval_report.json) |
| **Retrieval benchmark** *(124 queries, benchmark-only `intfloat/multilingual-e5-small`)* | TF-IDF `R@3 0.7016 / MRR@3 0.5403`<br>Embeddings `R@3 0.6452 / MRR@3 0.4140`<br>Hybrid `R@3 0.6935 / MRR@3 0.5511` | `pip install -r requirements-benchmark.txt && python scripts/compare_retrieval.py` → [`docs/retrieval_comparison.md`](docs/retrieval_comparison.md) |
| **Offline test suite** | **100 passed** (0 failed) | `pytest --cov=app --cov-report=term-missing --cov-fail-under=68` ([`docs/audits/final-2.md`](docs/audits/final-2.md)) |
| **Code coverage (`app/`)** | **80.77%** (1217 stmts, 234 miss; baseline was 67%) | `pytest --cov=app --cov-report=term-missing --cov-fail-under=68` ([`docs/audits/final-2.md`](docs/audits/final-2.md)) |
| **Offline regression check** *(mocked LLM — **not** live model quality)* | **0.9833** avg (`T1: 0.9667`, `T2: 1.0000`) | `python scripts/eval_gate.py --run-offline --report eval/offline_eval_report.json` |
| **Golden set / LLM-judge review status** | **0 / 120** golden labels reviewed; **0 / 20** hand-scored judge samples | [`eval/golden/tickets_labeled.jsonl`](eval/golden/tickets_labeled.jsonl) *(no live F1 claimed yet)* |
| **Synthetic corpus** | **500** tickets, **50** accounts, **9** Markdown KB manuals | `data/`, `knowledge-base/` |

---

## Quick Start

### 1. Install & Configure

```bash
git clone https://github.com/KartikRaut09/DeskMind---AI-Support-TAM-Portal.git
cd DeskMind---AI-Support-TAM-Portal
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
```

Set `LLM_API_KEY`, `LLM_MODEL`, and `LLM_BASE_URL` in `.env` (leave `REDIS_URL=` blank when running without Redis; use `?demo=true` on API calls to run without any API key).

### 2. Run Locally (SQLite + FastAPI + Streamlit)

```bash
# Terminal 1: migrate DB and start API
alembic upgrade head
uvicorn app.api.main:app --reload --port 8000

# Terminal 2: start Streamlit portal (calls the API at API_BASE_URL)
streamlit run app/streamlit_app.py --server.port 8501
```

### 3. Alternative Run Modes

```bash
# Full API + PostgreSQL stack (requires Docker)
docker compose up --build

# CLI offline demo (no API key required)
python -m app.main --demo
```

- **Interactive API docs:** `http://localhost:8000/docs`
- **Streamlit UI:** `http://localhost:8501`
- **Live static Web UI (zero backend needed):** https://desk-mind-ai-support-tam-portal-ezu.vercel.app/

---

## API Reference

| Method & Path | Purpose | Notes |
| --- | --- | --- |
| `GET /health` | Liveness/readiness probe | Runs `SELECT 1`; returns `503` if DB unavailable |
| `GET /metrics` | Prometheus scrape endpoint | Request counts, latency histogram, LLM errors, cache hits |
| `POST /triage` | Run LangGraph triage & persist result | Accepts `TicketInput`; optional `?demo=true`; queues `P1` / grounding failures |
| `GET /account-health/{account_id}` | Generate & persist TAM health brief | Exact `account_id` match; `404` if missing; optional `?demo=true` |
| `GET /graph/product/{product}` | Query NetworkX knowledge graph | Returns `affected_accounts` and `kb_sections`; `404` if missing |

Example request (offline deterministic demo mode):

```bash
curl -s -X POST "http://localhost:8000/triage?demo=true" \
  -H "Content-Type: application/json" \
  -d '{"subject":"Webhook from CloudSync not reaching Snowflake","body":"Webhooks failing with 9175 errors."}'
```

---

## Verification & Local CI Gate

Run the exact checks enforced by [`.github/workflows/ci.yml`](.github/workflows/ci.yml) plus dead-code and dependency audits:

```bash
ruff check .
ruff format --check .
vulture app tests scripts --min-confidence 80
deptry .
pytest --cov=app --cov-report=term-missing --cov-fail-under=68
python scripts/eval_gate.py --run-offline --report eval/offline_eval_report.json
```

Evaluation gate thresholds live in [`eval/thresholds.json`](eval/thresholds.json), locked to the Phase 0 live baseline (`0.7840` avg, `0.7278` Task 1, `0.8403` Task 2, critical cases `T1-06: 0.8`, `T2-04: 1.0`, `T2-06: 1.0`).

Generate a repeated evaluation report saved to `eval_runs`:

```bash
python scripts/run_eval_report.py --offline --runs 3 --out eval/reports/latest.md
```

---

## Deployment & Observability

- **Structured logging & metrics ([`app/observability.py`](app/observability.py)):** JSON logs with `request_id` (echoed via `X-Request-ID`), plus Prometheus metrics `deskmind_http_requests_total`, `deskmind_http_request_duration_seconds`, `deskmind_llm_errors_total`, and `deskmind_cache_hits_total`.
- **Docker ([`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml)):** Multi-stage non-root image (`deskmind` user) with `/health` `HEALTHCHECK`, paired with `postgres:16-alpine`.
- **AWS Terraform & OIDC CD ([`infra/`](infra/), [`.github/workflows/cd.yml`](.github/workflows/cd.yml), [`docs/deploy.md`](docs/deploy.md)):** App Runner, RDS `db.t4g.micro`, ECR (lifecycle keeps last 5 images), Secrets Manager, CloudWatch Logs (14-day retention), AWS Budget alarm, and GitHub OIDC IAM role (no long-lived AWS keys).
- **Local Kubernetes ([`k8s/`](k8s/), [`Makefile`](Makefile), [`docs/k8s.md`](docs/k8s.md)):** Non-root Deployment with probes & resource limits, ClusterIP Service, ConfigMap, Secret template, and `make kind-up` / `make kind-down`.

---

## Repository Structure

```text
DeskMind/
├── app/
│   ├── api/main.py            # FastAPI endpoints, middleware, /metrics
│   ├── db/                    # SQLAlchemy 2.0 models & session management
│   ├── eval/                  # sklearn metrics, confusion matrix, LLM-as-judge
│   ├── account_health.py      # 90-day windowing, signals, verbatim quote checks
│   ├── cache.py               # Optional SHA-256 Redis cache w/ graceful fallback
│   ├── config.py              # Environment config (LLM_*, DATABASE_URL, REDIS_URL)
│   ├── data.py                # JSON & Markdown loaders
│   ├── evaluation.py          # 12-case anti-gaming evaluation harness
│   ├── graph.py               # NetworkX knowledge graph & queries
│   ├── main.py                # CLI demo & shared offline mock LLM stubs
│   ├── observability.py       # JSON logging & Prometheus counters/histograms
│   ├── retrieval.py           # Heading-chunked TF-IDF retrieval
│   ├── routing.py             # Deterministic SLA routing hierarchy
│   ├── schemas.py             # Strict Pydantic v2 contracts (extra="forbid")
│   ├── streamlit_app.py       # API-backed Streamlit portal
│   ├── triage.py              # Prompt builder, LLM call, grounding guard
│   └── workflow.py            # 6-node LangGraph StateGraph + MemorySaver
├── alembic/                   # Migrations 0001_initial → 0003_human_review_queue
├── data/                      # 500 synthetic tickets & 50 synthetic accounts
├── knowledge-base/            # 9 Markdown product, billing & troubleshooting manuals
├── eval/                      # Golden JSONL (120 drafted), thresholds, reports
├── infra/                     # Terraform AWS App Runner + RDS + OIDC stack
├── k8s/                       # Kubernetes Deployment, Service, ConfigMap, Secret template
├── scripts/                   # eval_gate.py, run_eval_report.py, compare_retrieval.py
├── tests/                     # 100 offline unit, API, workflow, metrics & cache tests
├── docs/                      # Design note, deploy/k8s guides, benchmark & audit logs
├── Dockerfile / docker-compose.yml / Makefile / pyproject.toml
├── requirements.txt / requirements-dev.txt / requirements-benchmark.txt
└── RESUME_FACTS.md            # Verified, source-linked facts only
```

---

## Documentation Index

- [`docs/design_note.md`](docs/design_note.md) — system design, failure modes, and scaling trade-offs
- [`docs/retrieval_comparison.md`](docs/retrieval_comparison.md) — TF-IDF vs embeddings vs hybrid benchmark
- [`docs/deploy.md`](docs/deploy.md) — AWS App Runner + RDS Terraform setup, cost estimate, teardown
- [`docs/k8s.md`](docs/k8s.md) — local `kind` deployment and Prometheus observability
- [`docs/demo_script.md`](docs/demo_script.md) — 2–3 minute walkthrough script
- [`docs/audits/final-2.md`](docs/audits/final-2.md) — latest clean-clone repository audit
- [`RESUME_FACTS.md`](RESUME_FACTS.md) — measured facts only (no unverified claims)

---

## Limitations & Verification Status

- **Human evaluation pending:** `0 / 120` drafted golden labels in `eval/golden/tickets_labeled.jsonl` have been reviewed, and `0 / 20` responses are hand-scored for judge calibration. No live F1 is claimed until human review is completed.
- **Not verified on this Windows host:** `docker`, `terraform`, `kind`, `kubectl`, `make`, `redis-server`, and `gitleaks` are not installed here, so Docker builds/Compose, `terraform fmt`/`validate`, `make kind-up`, live Redis caching, and `gitleaks` remain **not verified** (a full git-blob regex scan returned zero secrets/AWS account IDs).
- **Prototype scope:** Synthetic data only; production deployment requires PII redaction before LLM egress, auth/RBAC on API routes, durable `PostgresSaver` checkpointing, and multi-provider failover.

## What I Would Do Next

1. Review all 120 labels in `eval/golden/tickets_labeled.jsonl`, hand-score 20 drafts for `app/eval/judge.py`, run repeated live evaluations (`scripts/run_eval_report.py --runs 5`), and tighten `eval/thresholds.json`.
2. Replace `MemorySaver` with a durable SQL checkpointer (`PostgresSaver`) for multi-replica deployments.
3. Verify `docker compose up --build`, `make kind-up`, live Redis, and `terraform fmt && terraform validate` in a Linux/Docker environment.
4. Add async queueing (SQS/Celery), token-bucket rate limiting, and OpenTelemetry tracing ahead of 10× traffic.

---

<div align="center">

Built by [Kartik Raut](https://github.com/KartikRaut09) • Synthetic dataset for engineering demonstration

</div>
