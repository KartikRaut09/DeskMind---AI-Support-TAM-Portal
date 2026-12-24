# DeskMind v2

**DeskMind** is an AI support triage and TAM account-health service built with FastAPI, SQLAlchemy/Alembic, LangGraph, NetworkX, scikit-learn, and Pydantic v2. It pairs OpenAI-compatible LLM inference (`LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL`; default Google Gemini `gemini-3.6-flash`) with deterministic guardrails—TF-IDF knowledge-base grounding, strict schema validation, SLA routing precedence, and verbatim ticket-evidence checks—backed by an automated CI evaluation gate, Prometheus metrics, structured JSON logging, Terraform AWS deployment configs, and Kubernetes manifests.

[![CI](https://github.com/KartikRaut09/DeskMind---AI-Support-TAM-Portal/actions/workflows/ci.yml/badge.svg)](https://github.com/KartikRaut09/DeskMind---AI-Support-TAM-Portal/actions/workflows/ci.yml)
[![Live Static Demo](https://img.shields.io/badge/Live%20Demo-Vercel-000000?logo=vercel&logoColor=white)](https://desk-mind-ai-support-tam-portal-ezu.vercel.app/)
[![Tests](https://img.shields.io/badge/Tests-99%20Passed-brightgreen?logo=pytest)](tests/)

> All tickets, accounts, and knowledge-base manuals in this repository are synthetic.

## Architecture

```mermaid
flowchart LR
    UI["Streamlit UI / Client"] --> API["FastAPI Service (app/api/main.py)"]
    API --> MW["JSON Logging + Request ID + Prometheus /metrics"]
    API --> LG["LangGraph StateGraph (app/workflow.py)"]
    LG --> N1["normalize"] --> N2["retrieve (TF-IDF + optional Redis)"] --> N3["triage (LLM)"] --> N4["ground_check"] --> N5["route (SLA rules)"] --> N6["review_gate"]
    N6 --> DB["PostgreSQL / SQLite (SQLAlchemy + Alembic)"]
    API --> AH["Account Health Briefs (app/account_health.py)"] --> DB
    API --> KG["NetworkX Knowledge Graph (app/graph.py)"]
```

- **Endpoints:** `GET /health`, `GET /metrics`, `POST /triage` (optional `?demo=true`), `GET /account-health/{account_id}` (optional `?demo=true`), `GET /graph/product/{product}`.
- **Database tables:** `tickets`, `triage_results`, `account_briefs`, `eval_runs`, `human_review_queue`.

## Quick Start

```bash
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env   # set LLM_API_KEY (or use ?demo=true offline)
```

**API (local SQLite):**
```bash
alembic upgrade head
uvicorn app.api.main:app --reload
```

**API + PostgreSQL (Docker Compose):**
```bash
docker compose up --build
```

**Streamlit UI (calls the API at `API_BASE_URL`):**
```bash
streamlit run app/streamlit_app.py
```

**CLI offline demo:**
```bash
python -m app.main --demo
```

## Decisions & Trade-offs

- **TF-IDF kept over embeddings/hybrid:** On 124 offline queries with `intfloat/multilingual-e5-small` (used because local `all-MiniLM-L6-v2` weights were unavailable), hybrid edged TF-IDF by `+0.0108` MRR@3 (`0.5511` vs `0.5403`) while scoring lower on Recall@3 (`0.6935` vs `0.7016`). Keeping TF-IDF avoids ~2 GB of PyTorch/`sentence-transformers` runtime overhead (`sentence-transformers` is isolated in [`requirements-benchmark.txt`](requirements-benchmark.txt)).
- **Plain-Python guardrails, not LLM self-checks:** Pydantic schema validation (`extra="forbid"`), KB match checks (`KNOWN_ISSUE_MIN_SCORE = 0.20`), SLA routing precedence, and verbatim quote matching run deterministically in Python so policy cannot be prompt-injected or hallucinated.
- **Human-review queue over silent low-confidence output:** Failed KB grounding and `P1` escalations persist to `human_review_queue` via LangGraph's `review_gate` node.
- **App Runner over ECS Fargate:** Terraform targets App Runner + `db.t4g.micro` RDS to avoid the fixed ~$16–$22/month Application Load Balancer cost of ECS Fargate.

## Measured Results

| Metric | Value | Source Command / File |
| --- | --- | --- |
| Live baseline eval (prior Groq run) | **0.7840** avg (`T1: 0.7278`, `T2: 0.8403`, 3/12 passed) | `eval/live_eval_report.json` |
| Retrieval benchmark (124 queries, benchmark-only `intfloat/multilingual-e5-small`) | TF-IDF `R@3 0.7016 / MRR@3 0.5403`; Embeddings `0.6452 / 0.4140`; Hybrid `0.6935 / 0.5511` | `pip install -r requirements-benchmark.txt && python scripts/compare_retrieval.py` → [`docs/retrieval_comparison.md`](docs/retrieval_comparison.md) |
| Offline test suite | **100 passed** | `pytest --cov=app --cov-report=term-missing --cov-fail-under=68` |
| Code coverage (`app/`) | **TBD** (updated after clean-clone run) | `pytest --cov=app --cov-report=term-missing --cov-fail-under=68` |
| Offline regression check (**mocked LLM — not live model quality**) | **0.9833** avg (`T1: 0.9667`, `T2: 1.0000`) | `python scripts/eval_gate.py --run-offline --report eval/offline_eval_report.json` |
| Human review progress (golden set / LLM judge) | **0 / 120** golden labels reviewed; **0 / 20** hand-scored judge samples | `eval/golden/tickets_labeled.jsonl` (no live F1 claimed yet) |

## Verification & Local CI Gate

```bash
ruff check .
ruff format --check .
vulture app tests scripts --min-confidence 80
deptry .
pytest --cov=app --cov-report=term-missing --cov-fail-under=68
python scripts/eval_gate.py --run-offline --report eval/offline_eval_report.json
```

## Documentation

- [`docs/demo_script.md`](docs/demo_script.md) — 2–3 minute demo walkthrough and narration
- [`docs/design_note.md`](docs/design_note.md) — system architecture, guardrails, and trade-offs
- [`docs/retrieval_comparison.md`](docs/retrieval_comparison.md) — TF-IDF vs embeddings vs hybrid results
- [`docs/deploy.md`](docs/deploy.md) — AWS App Runner + RDS Terraform setup, cost estimate, teardown
- [`docs/k8s.md`](docs/k8s.md) — local `kind` deployment and Prometheus observability
- [`RESUME_FACTS.md`](RESUME_FACTS.md) — verified, source-linked facts only
- [`docs/audits/`](docs/audits/) — phase-by-phase and final audit reports

## Limitations

- **Drafted golden labels:** `0 / 120` rows in `eval/golden/tickets_labeled.jsonl` have been human-reviewed yet; no live F1 is claimed.
- **Unverified judge calibration:** `0 / 20` human-scored responses have been supplied for `app/eval/judge.py`.
- **Not verified on this Windows host:** `docker`, `terraform`, `kind`, `kubectl`, `make`, `redis-server`, and `gitleaks` are not installed here, so Docker builds, Terraform validate/apply, `kind` deploys, live Redis caching, and `gitleaks` remain **not verified**.
- **Synthetic corpus:** all data and manuals are fictional.

## What I Would Do Next

1. Review and correct all 120 labels in `eval/golden/tickets_labeled.jsonl` and score 20 responses by hand to calibrate the LLM judge.
2. Run repeated live evaluations against the verified golden set, store results in `eval_runs`, and tighten `eval/thresholds.json`.
3. Add a durable LangGraph SQL checkpointer (`PostgresSaver`) to replace `MemorySaver` for multi-replica deployments.
4. Run `terraform fmt`/`validate`/`plan`/`apply` manually and verify `docker compose up --build` and `make kind-up` on Linux/Docker Desktop.
