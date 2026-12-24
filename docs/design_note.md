# DeskMind v2 — Architecture & Design Note

## 1. System Overview

DeskMind v2 wraps the core Python triage and account-health pipelines behind a **FastAPI** service (`app/api/main.py`) with **SQLAlchemy 2.0 + Alembic** persistence (`tickets`, `triage_results`, `account_briefs`, `eval_runs`, `human_review_queue`). LLM inference uses any OpenAI-compatible endpoint configured via `LLM_API_KEY`, `LLM_MODEL`, and `LLM_BASE_URL` (default Google Gemini `gemini-3.6-flash`). The Streamlit portal (`app/streamlit_app.py`) calls the API exclusively via `httpx` so there is a single execution path.

## 2. Task 1 — LangGraph Triage Workflow

`app/workflow.py` compiles a deterministic **LangGraph `StateGraph`** with a `MemorySaver` checkpointer:

`normalize → retrieve → triage → ground_check → route → review_gate`

- **Deterministic guardrails stay in plain Python:** Pydantic v2 validation (`extra="forbid"`), KB match verification (`KNOWN_ISSUE_MIN_SCORE = 0.20`), and SLA routing precedence (`P1 / Data Loss → Specialized Teams → Security Areas → Product Teams`).
- **Human-in-the-loop gate:** tickets with failed KB grounding (LLM asserted `known_issue=True` without a verified top-3 chunk) or `P1` urgency are recorded in `human_review_queue`.

## 3. Task 2 — TAM Account Health Briefs

`app/account_health.py` matches accounts strictly by exact `account_id`, anchors the 90-day ticket window to the dataset's maximum timestamp (`2026-05-22`), aggregates deterministic signals, and enforces verbatim substring matching on every ticket-backed `evidence_quote`.

## 4. Knowledge Graph & Retrieval

- **Knowledge Graph (`app/graph.py`):** NetworkX `MultiDiGraph` over `Account`, `Ticket`, `Product`, `KBSection`, and `Team` nodes, exposed via `GET /graph/product/{product}` (`accounts_affected_by_product`, `kb_sections_for_product`).
- **Retrieval (`app/retrieval.py`):** In-memory TF-IDF cosine similarity over heading-chunked Markdown manuals with optional SHA-256-keyed Redis caching (`app/cache.py`, no-op when `REDIS_URL` is unset).
- **Benchmark (`docs/retrieval_comparison.md`):** On 124 offline queries with `intfloat/multilingual-e5-small`, TF-IDF achieved Recall@3 `0.7016` / MRR@3 `0.5403`, embeddings achieved `0.6452` / `0.4140`, and hybrid achieved `0.6935` / `0.5511`. TF-IDF was kept in production to avoid adding PyTorch/`sentence-transformers` overhead for `+0.0108` MRR@3 and `-0.0081` Recall@3.

## 5. Evaluation & Quality Gate

- **Historical live baseline (`eval/live_eval_report.json`):** Prior Groq `llama-3.3-70b-versatile` run scored `0.7840` average (`Task 1: 0.7278`, `Task 2: 0.8403`, `3/12` passed).
- **CI Gate (`.github/workflows/ci.yml`, `scripts/eval_gate.py`, `eval/thresholds.json`):** Enforces ruff lint/format, `pytest --cov-fail-under=68`, an **offline regression check** (`0.9833` avg with mocked LLM — **not** live model quality; `T1-04` honestly scores `0.8` because TF-IDF top score is `0.1863 < 0.20`), and Docker build.
- **Phase 4 Metrics (`app/eval/metrics.py`, `app/eval/judge.py`):** Per-class precision/recall/F1, macro F1, confusion matrices, repeated-run mean ± std stored in `eval_runs`, and an LLM-as-judge rubric with human-agreement calculation. Currently **0 / 120** golden tickets in `eval/golden/tickets_labeled.jsonl` are human-reviewed and **0 / 20** responses are hand-scored for judge agreement.

## 6. Deployment & Observability

- **Observability (`app/observability.py`):** Structured JSON logs with `request_id` (`X-Request-ID` header) and Prometheus `/metrics` (`deskmind_http_requests_total`, `deskmind_http_request_duration_seconds`, `deskmind_llm_errors_total`, `deskmind_cache_hits_total`).
- **AWS (`infra/`, `.github/workflows/cd.yml`, `docs/deploy.md`):** Terraform for App Runner (avoids ECS ALB fixed cost), RDS PostgreSQL `db.t4g.micro`, ECR, Secrets Manager, CloudWatch Logs, AWS Budget alarm, and GitHub OIDC IAM role.
- **Kubernetes (`k8s/`, `Makefile`, `docs/k8s.md`):** Non-root Deployment with probes and resource limits, ClusterIP Service, ConfigMap, Secret template, and `kind-up`/`kind-down` targets.

## 7. Security & Production Limitations

- Never commit `.env`, API keys, or real Kubernetes/Terraform secrets.
- Production deployments require PII scrubbing before external LLM egress, durable checkpointers (`PostgresSaver`), RBAC/auth on API endpoints, human-verified golden evaluation sets, and multi-provider failover.
