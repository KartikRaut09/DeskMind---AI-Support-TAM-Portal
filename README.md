<div align="center">

# 🛡️ DeskMind

### AI Support & TAM Intelligence Platform

*Enterprise-grade AI platform for intelligent ticket triage, SLA routing, and account health intelligence*

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://desk-mind-ai-support-tam-portal-ezu.vercel.app/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io)
[![Gemini](https://img.shields.io/badge/Google%20Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://aistudio.google.com)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white)](https://docs.pydantic.dev)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-71%20Passed-brightgreen?style=for-the-badge&logo=pytest)](tests/)
[![CI](https://github.com/KartikRaut09/DeskMind---AI-Support-TAM-Portal/actions/workflows/ci.yml/badge.svg)](https://github.com/KartikRaut09/DeskMind---AI-Support-TAM-Portal/actions/workflows/ci.yml)

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Repository Structure](#-repository-structure)
- [Quick Start](#-quick-start)
- [Core Modules](#-core-modules)
  - [Task 1 — Ticket Triage](#task-1--intelligent-ticket-triage)
  - [Task 2 — Account Health](#task-2--tam-account-health-briefs)
- [Interactive User Interfaces](#-interactive-user-interfaces)
  - [1. Standalone Enterprise Web UI](#1-standalone-enterprise-web-ui-github-pages)
  - [2. Python Streamlit Application](#2-python-streamlit-application)
- [Evaluation Harness](#-evaluation-harness)
- [Test Suite](#-test-suite)
- [Benchmark Results](#-benchmark-results)
- [Engineering Decisions](#-engineering-decisions--trade-offs)
- [System Limitations](#-system-limitations)
- [Design Note](#-technical-design-note)

---

## 🌟 Overview

**DeskMind** is an end-to-end AI-powered support intelligence platform built in Python 3.10. It combines **constrained LLM reasoning** with **deterministic business guardrails** to automate the two most time-critical workflows in enterprise B2B SaaS support operations:

1. **Intelligent Ticket Triage** — Classifies, routes, and drafts responses for incoming support tickets with grounded knowledge-base matching and hallucination guards.
2. **TAM Account Health Briefs** — Generates executive-ready QBR briefings with verbatim ticket evidence, churn risk signals, and actionable talking points.

Operating over a synthetic dataset of **500 support tickets**, **50 customer accounts**, and **9 Markdown product knowledge-base manuals**, DeskMind demonstrates production-grade AI engineering patterns applicable to real enterprise environments.

> ⚠️ All data in this repository is entirely synthetic and fictional.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🎯 **Smart Triage** | LLM-powered classification of product, category, urgency (P1–P4) and responder team |
| 📚 **KB Grounding** | TF-IDF cosine similarity retrieval over 9 Markdown product manuals |
| 🛡️ **Hallucination Guard** | Independent re-validation of all LLM knowledge-base claims |
| 🔀 **Deterministic SLA Routing** | Rule-based precedence routing — P1 / Data Loss → Security → Product Teams |
| 🏥 **Account Health Briefs** | Executive summaries with verbatim ticket evidence and churn risk scoring |
| 🔒 **Anti-Gaming Eval** | Zero-access answer-key evaluation harness with zero-failure gates |
| 🖥️ **Interactive UI** | Full Streamlit portal with offline demo mode |
| ✅ **71 Tests** | 100% offline unit and regression test coverage |

---

## 🏗️ Architecture

### Task 1 — Ticket Triage Pipeline

```
Support Ticket (Dict / Free-Text / TicketInput)
          │
          ▼
  Input Normalization & Pydantic Validation
          │
          ▼
  In-Memory TF-IDF KB Retrieval              ← knowledge-base/ (9 Markdown manuals)
          │
          ▼
  LLM Inference (JSON Mode)                  ← Google Gemini / OpenAI-compatible API
          │
          ▼
  Independent Grounding Validation           ← Hallucination Guard (re-runs retrieval)
          │
          ▼
  Deterministic SLA Routing Hierarchy        ← app/routing.py
          │
          ▼
  Structured Triage Result
  (Product · Category · Urgency · Team · Draft Response · KB Citation)
```

### Task 2 — TAM Account Health Pipeline

```
Account ID Input  (e.g. ACC-3336)
          │
          ▼
  Exact Account Metadata Lookup              ← data/accounts.json (zero name hallucination)
          │
          ▼
  90-Day Ticket Filtering                    ← Anchored to dataset ref: 2026-05-22
          │
          ▼
  Deterministic Signal Aggregation           ← NPS · Seats · Churn Indicators · P1 Count
          │
          ▼
  LLM Narrative Synthesis                    ← Executive Summary & QBR Talking Points
          │
          ▼
  Verbatim Evidence Verification             ← Exact substring matching against source tickets
          │
          ▼
  TAM Account Health Brief
  (Summary · Risks · Talking Points · Evidence Quotes)
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.10 / 3.11 |
| **Schema Validation** | Pydantic v2 (`extra="forbid"`, strict mode) |
| **Retrieval Engine** | scikit-learn TF-IDF + cosine similarity |
| **LLM Inference** | Google Gemini via OpenAI-compatible API (`LLM_*` env vars) |
| **API Endpoints** | `POST /triage`, `GET /account-health/{account_id}`, `GET /health` (optional `?demo=true` for mock LLM) |
| **API Service** | FastAPI + Uvicorn (`POST /triage`, `GET /account-health/{account_id}`, `GET /health`) |
| **Database** | SQLAlchemy 2.0 + Alembic (PostgreSQL in Docker Compose, SQLite for local/tests) |
| **Web Interface** | Streamlit (calls FastAPI via `httpx`) |
| **Testing** | pytest (71 tests, 100% offline) |
| **Config Management** | python-dotenv |

---

## 📁 Repository Structure

```
deskmind/
├── app/
│   ├── __init__.py           # DeskMind application package
│   ├── account_health.py     # Task 2: 90-day windowing, signal aggregation, executive briefs
│   ├── config.py             # Environment configuration & LLM model settings
│   ├── data.py               # Cached JSON and Markdown data loaders
│   ├── evaluation.py         # Task 3: 12-case evaluation harness & scoring logic
│   ├── main.py               # CLI demonstration entry point
│   ├── retrieval.py          # Markdown chunking, TF-IDF vectorization & ranking
│   ├── routing.py            # Deterministic SLA team dispatch rules
│   ├── schemas.py            # Strict Pydantic models & validation contracts
│   ├── streamlit_app.py      # Interactive Streamlit portal
│   └── triage.py             # Task 1: Prompt assembly, LLM triage, grounding verification
│
├── data/
│   ├── accounts.json         # 50 synthetic enterprise customer accounts
│   └── tickets.json          # 500 synthetic customer support tickets
│
├── docs/
│   └── design_note.md        # Engineering architecture & design note
│
├── eval/
│   ├── eval_report.json      # Deterministic mock evaluation baseline report
│   └── live_eval_report.json # Measured live evaluation benchmark report
│
├── knowledge-base/           # 9 product, troubleshooting, billing & onboarding manuals
│
├── prompts/
│   ├── account_health_v1.txt # Structured prompt for TAM account health synthesis
│   └── triage_v1.txt         # Structured prompt for ticket triage & first responses
│
├── tests/                    # 71 offline unit and regression tests
├── .env.example              # Environment credentials template
├── .gitignore                # Excludes .env, caches, virtual environments
├── DATA_SCHEMA.md            # Dataset schema documentation
├── index.html                # Standalone enterprise web UI (GitHub Pages / Vercel)
├── README.md                 # This file
└── requirements.txt          # Production and development dependencies
```

---

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/KartikRaut09/DeskMind---AI-Support-TAM-Portal.git
cd DeskMind---AI-Support-TAM-Portal
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Copy the example and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```env
# Google Gemini (via Google AI Studio — OpenAI-compatible endpoint)
LLM_API_KEY=your_gemini_api_key_here
LLM_MODEL=gemini-3.6-flash
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
```

> 🔑 Get a free Gemini API key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey)

> 🔒 **Security**: `.env` is excluded from Git via `.gitignore`. Never commit API keys.

### 4. Run

**Start the API service (local SQLite):**
```bash
alembic upgrade head
uvicorn app.api.main:app --reload
```

**Start the API + PostgreSQL stack with Docker Compose:**
```bash
docker compose up --build
```

**Interactive Streamlit UI** (calls the API at `API_BASE_URL`):
```bash
streamlit run app/streamlit_app.py
```

**Offline CLI demo** (no API key required):
```bash
python -m app.main --demo
```

**Live CLI inference** (requires API key):
```bash
python -m app.main
```

---

## 🔧 Core Modules

### Task 1 — Intelligent Ticket Triage

**Capabilities:**
- Accepts `dict`, `TicketInput` objects, or raw free-text strings
- Classifies **Product**, **Product Area**, **Category** (8 classes), **Urgency** (`P1`–`P4`)
- Detects documented known issues via TF-IDF knowledge-base grounding
- Enforces deterministic responder routing:

```
P1 / Data Loss  →  Security Issues  →  Specialized Categories  →  Product Teams
```

- Generates draft first responses for support engineers

**Usage:**

```python
from app.triage import triage_ticket

# Structured dictionary input
result = triage_ticket(
    {
        "subject": "Webhook from CloudSync not reaching Snowflake",
        "body": "Our CloudSync webhooks are not being delivered to Snowflake. "
        "We've verified the endpoint is reachable. Failed deliveries: 9,175.",
    }
)

print(result.model_dump_json(indent=2))
```

```python
# Raw free-text input
result = triage_ticket(
    "Users cannot authenticate through Azure AD SSO on WorkflowEngine. "
    "Error: INVALID_CONFIGURATION: missing required field 'endpoint'."
)
```

**Sample Output:**

```json
{
  "product": "CloudSync",
  "product_area": "Integrations",
  "category": "Integration",
  "urgency": "P2",
  "reasoning": "Recurring webhook delivery failures with over 9,000 failed requests.",
  "known_issue": true,
  "knowledge_base": {
    "matched": true,
    "path": "troubleshooting/performance-and-integrations.md",
    "section": "Troubleshooting: Integration Issues > Common Integration Errors",
    "score": 0.398038
  },
  "recommended_team": "Integrations Support",
  "first_response": "Thank you for reaching out. We are investigating the CloudSync webhook delivery failure to Snowflake. Please ensure your endpoint IP allowlisting matches our documentation while our integration team reviews your delivery logs."
}
```

---

### Task 2 — TAM Account Health Briefs

**Capabilities:**
- Exact `account_id` lookup (zero company-name hallucination)
- Deterministic **90-day ticket window** anchored to dataset reference date
- Aggregates: Health Status, Usage Trend, Active Seats, Open Tickets, NPS, Renewal Date
- Generates **3–5 sentence executive summaries** and QBR talking points
- Extracts `AccountRisk` entries with **verbatim substring evidence quotes**
- Handles accounts with no recent ticket history without fabrication

**Usage:**

```python
from app.account_health import summarize_account_health

result = summarize_account_health("ACC-3336")
print(result.model_dump_json(indent=2))
```

**Sample Output:**

```json
{
  "account_id": "ACC-3336",
  "company": "Omni Consumer Products",
  "health_status": "At Risk",
  "usage_trend": "Inactive",
  "open_tickets": 7,
  "p1_tickets_last_30d": 3,
  "renewal_date": "2026-06-25",
  "executive_summary": "Omni Consumer Products is currently At Risk with an Inactive usage trend and 7 open tickets. Three P1 escalations occurred in the last 30 days and the customer is evaluating competing vendors. Contract renewal is approaching, requiring proactive executive intervention.",
  "risks": [
    {
      "risk_type": "Operational",
      "severity": "High",
      "ticket_id": "TKT-10293",
      "evidence_quote": "DataBridge Pro running extremely slowly for our team"
    },
    {
      "risk_type": "Churn",
      "severity": "Critical",
      "explanation": "Decision maker evaluating competing vendor combined with inactive usage trend."
    }
  ],
  "talking_points": [
    "Address DataBridge Pro performance degradation in the EU-West region.",
    "Review customer satisfaction drivers and address competing vendor evaluation.",
    "Align on renewal timeline and roadmap commitments within the next 89 days."
  ]
}
```

---

## 🖥️ Interactive User Interfaces

DeskMind provides two complementary user interfaces depending on the deployment need:

### 1. Standalone Enterprise Web UI (Vercel & GitHub Pages)

A clean, corporate, high-performance interface with **zero backend dependencies**, designed for instant demonstration and portfolio review without server cold starts or API quotas.

- 🌐 **Live Demo (Vercel)**: [https://desk-mind-ai-support-tam-portal-ezu.vercel.app/](https://desk-mind-ai-support-tam-portal-ezu.vercel.app/)
- 🌐 **Mirror (GitHub Pages)**: [https://kartikraut09.github.io/DeskMind---AI-Support-TAM-Portal/](https://kartikraut09.github.io/DeskMind---AI-Support-TAM-Portal/)
- 📄 **Source File**: [`index.html`](index.html)
- 💼 **Design Language**: Calm enterprise B2B SaaS palette (Inter font, slate background `#F8FAFC`, 1px borders `#E2E8F0`, restrained `#2563EB` blue accents).

**Key Capabilities:**
- **Scenario Loader**: 1-click presets for Webhook Delivery Failures, Azure AD SSO Outages, and Feature Requests.
- **Classification Strip**: Structured product, area, category, P1–P4 urgency badge, and assigned SLA team.
- **Grounding Citation**: Direct Markdown KB path citations with interactive copy and confidence scores.
- **Executive Health Overview**: 4-metric overview (ARR, Active Seats, Open Tickets, Renewal Date) with color-coded health status banners and QBR talking points.

---

### 2. Python Streamlit Application

The full-stack Python portal connecting directly to the live backend algorithms, in-memory TF-IDF index, and Gemini LLM inference.

```bash
streamlit run app/streamlit_app.py
```

| Tab | Functionality |
|---|---|
| 🎫 **Ticket Triage** | Live LLM ticket classification, independent grounding verification, and draft responses. |
| 📊 **Account Health** | Live signal processing across all 50 synthetic customer accounts with exact substring quote validation. |
| ⚙️ **Configuration Sidebar** | Real-time model switcher (`gemini-3.6-flash`), API key connectivity status, and offline demo toggle. |

---

## 🧪 Evaluation Harness

DeskMind includes an **anti-gaming evaluation harness** benchmarking 12 comprehensive cases:
- **6 Triage cases** — including adversarial urgency phrasing (`T1-06`)
- **6 Account Health cases** — including cross-company name mismatch traps (`T2-06`)

**Anti-Gaming Design:**

| Principle | Implementation |
|---|---|
| **Answer-Key Decoupling** | Runners receive only raw input — zero access to expected criteria |
| **Independent Grounding** | KB candidates re-validated by re-running retrieval independently |
| **Zero-Failure Gates** | Any failed critical sub-criterion fails the entire case |

**Run Evaluation Gate Locally (same checks as CI):**

```bash
ruff check .
ruff format --check .
pytest --cov=app --cov-report=term-missing --cov-fail-under=68
python scripts/eval_gate.py --run-offline --report eval/offline_eval_report.json
```

Thresholds live in [`eval/thresholds.json`](eval/thresholds.json) (set to the Phase 0 baseline in [`docs/audits/phase-0.md`](docs/audits/phase-0.md)).

**Run Live Evaluation:**

```bash
python -c "
from app.evaluation import run_evaluation, write_report
report = run_evaluation(evaluation_mode='live')
write_report(report, path='eval/live_eval_report.json')
"
```

---

## ✅ Test Suite

```bash
python -m pytest
```

```
============================= 71 passed in 6.37s ==============================
```

All 71 unit and regression tests run **100% offline** with zero live API dependencies.

---

## 📊 Benchmark Results

| Metric | Result | Source |
|---|:---:|---|
| **Task 1 — Triage Quality Score** | `0.7278` | `eval/live_eval_report.json` |
| **Task 2 — Account Health Score** | `0.8403` | `eval/live_eval_report.json` |
| **Overall Live Average Score** | `0.7840` | `eval/live_eval_report.json` |
| **Unit & Regression Tests** | **71 / 71 ✅** | `pytest` |

---

## ⚙️ Engineering Decisions & Trade-Offs

**In-Memory TF-IDF vs. Vector Database**
> Selected lightweight TF-IDF over external vector stores (Pinecone, Weaviate). With 9 Markdown documents, TF-IDF provides sub-millisecond cold starts, deterministic retrieval, zero network latency, and zero infrastructure overhead. A dense embedding index would be appropriate at 1,000+ documents.

**Constrained LLM with Deterministic Guardrails**
> Generative models handle semantic synthesis and response drafting. All SLA routing, 90-day window boundaries, and ticket evidence verification are enforced by pure Python logic — never delegated to the LLM.

**Exact Account ID Matching**
> Ticket-to-account relationships are bound strictly by `account_id`, not company name or plan tier. This prevents the LLM from fabricating plausible-sounding but incorrect account associations.

**Verbatim Ticket Evidence Verification**
> AccountRisk entries with a `ticket_id` must provide an exact substring `evidence_quote` from the source ticket. This eliminates hallucinated customer claims in executive briefs.

**JSON Mode with Independent Schema Validation**
> LLM outputs are requested in JSON Object mode and subsequently validated against strict Pydantic v2 schemas with `extra="forbid"`. Invalid responses raise structured errors rather than silently passing malformed data.

---

## ⚠️ System Limitations

- **External Model Dependency** — Narrative summaries depend on LLM API availability and token throughput.
- **Free-Tier Quota** — Free-tier APIs can rate-limit high-frequency live evaluation batches.
- **Lexical Retrieval** — TF-IDF matches exact tokens and error codes effectively but cannot capture deep semantic synonym drift without vocabulary expansion.
- **Prototype Scope** — Built for demonstration over synthetic data. Production deployment requires enterprise SSO, PII scrubbing, audit logging, and multi-region LLM failover.

---

## 📐 Technical Design Note

Detailed architectural documentation is in [`docs/design_note.md`](docs/design_note.md), covering:

1. End-to-end pipeline architecture
2. Top 3 production failure modes, detection strategies, and mitigations
3. Latency vs. quality trade-offs (<200ms hard constraint adaptations)
4. Data sensitivity, PII redaction, and egress security controls
5. Scaling to 10× ticket volume (rate limiting, persistent search indexes, async workers)
6. Evaluation methodology and production deployment roadmap

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome. Feel free to check the [issues page](https://github.com/KartikRaut09/DeskMind---AI-Support-TAM-Portal/issues).

---

<div align="center">

**DeskMind** — *Smart support and account intelligence*

Made with ❤️ by [Kartik Raut](https://github.com/KartikRaut09)

</div>
