# Zycus AI Engineer – Product Support Intern Assignment

This repository implements an enterprise-grade AI product-support and Technical Account Management (TAM) intelligence platform for the Zycus technical assessment. The system provides intelligent support ticket triage, retrieval-grounded knowledge base matching, deterministic SLA responder routing, customer account health briefs with verbatim ticket evidence, an anti-gaming evaluation harness, and an interactive Streamlit demonstration UI.

---

## 1. Project Overview

Customer support and Technical Account Management teams handle high volumes of incoming technical inquiries and account risk signals. Manual classification introduces latency, human error, and SLA routing bottlenecks.

This project delivers an end-to-end AI platform built in Python 3.10 that combines constrained LLM reasoning with deterministic business guardrails. Operating over a synthetic dataset of **500 support tickets**, **50 customer accounts**, and **9 Markdown product knowledge-base manuals**, the system automates ticket categorization, identifies documented known issues, extracts verbatim risk evidence, and generates actionable executive briefings for Quarterly Business Reviews (QBRs). Note that all data is entirely synthetic and fictional.

---

## 2. Architecture

```text
[ Task 1: Ticket Triage Flow ]
Support Ticket (JSON / Free-Text)
      │
      ▼
Input Normalization & Pydantic Validation
      │
      ▼
In-Memory TF-IDF Knowledge-Base Retrieval (knowledge-base/)
      │
      ▼
Groq LLM Inference (llama-3.3-70b-versatile in JSON Mode)
      │
      ▼
Independent Grounding Validation & Hallucination Guard
      │
      ▼
Deterministic SLA Routing Hierarchy (app/routing.py)
      │
      ▼
Structured Triage Result (Product, Category, Urgency, Team, Draft Response)
```

```text
[ Task 2: TAM Account Health Flow ]
Account ID Input (e.g., ACC-3336)
      │
      ▼
Exact Account Metadata Lookup (data/accounts.json)
      │
      ▼
90-Day Ticket Filtering (Anchored to Dataset Reference: 2026-05-22)
      │
      ▼
Deterministic Account Signal Processing (NPS, Seats, Churn Indicators)
      │
      ▼
Groq LLM Synthesis (Executive Summary & QBR Talking Points)
      │
      ▼
Verbatim Ticket Evidence Verification (Exact Substring Matching)
      │
      ▼
TAM Account Health Brief
```

### Core Technologies
- **Language & Schemas**: Python 3.10 / 3.11 with strict Pydantic v2 validation (`extra="forbid"`).
- **Retrieval Engine**: Heading-preserving in-memory TF-IDF vectorization and cosine similarity (`scikit-learn`).
- **LLM Inference**: Groq API using `llama-3.3-70b-versatile` with JSON Object mode.
- **Testing & UI**: `pytest` test suite and `streamlit` web interface.

---

## 3. Repository Structure

```text
├── app/
│   ├── account_health.py    # Task 2: 90-day windowing, signal aggregation, executive briefs
│   ├── config.py            # Environment configuration & Groq model settings
│   ├── data.py              # Cached JSON and Markdown data loaders
│   ├── evaluation.py        # Task 3: 12-case evaluation harness & scoring logic
│   ├── main.py              # Single entry-point CLI demonstration runner
│   ├── retrieval.py         # Markdown section chunking, TF-IDF vectorization & ranking
│   ├── routing.py           # Deterministic SLA team dispatch rules
│   ├── schemas.py           # Strict Pydantic models & validation contracts
│   ├── streamlit_app.py     # Bonus: Interactive Streamlit portal
│   └── triage.py            # Task 1: Prompt assembly, LLM triage, grounding verification
├── data/
│   ├── accounts.json        # 50 synthetic enterprise customer accounts
│   └── tickets.json         # 500 synthetic customer support tickets
├── docs/
│   └── design_note.md       # Task 4: 600-word engineering design note
├── eval/
│   ├── eval_report.json     # Mock evaluation baseline report
│   └── live_eval_report.json# Initial live evaluation benchmark report
├── knowledge-base/          # 9 product, troubleshooting, billing & onboarding manuals
├── prompts/
│   ├── account_health_v1.txt# Structured prompt for TAM account health synthesis
│   └── triage_v1.txt        # Structured prompt for ticket triage & first responses
├── tests/                   # 71 offline unit and regression tests
├── .env.example             # Template for environment credentials
├── .gitignore               # Excludes .env, caches, and local virtual environments
├── DATA_SCHEMA.md           # Dataset schema documentation
├── README.md                # Project documentation & execution guide
└── requirements.txt         # Production and development dependencies
```

---

## 4. Setup & Installation

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

> **Security Note**: The `.env` file is excluded from Git via `.gitignore`. Never commit API keys or private credentials to version control. The `.env.example` file contains placeholders only. Live inference uses the Groq API (`llama-3.3-70b-versatile`).

---

## 5. Quick Start / Single Entry Point

To verify the installation and demonstrate both Task 1 and Task 2 immediately without requiring a live Groq API key:
```bash
python -m app.main --demo
```

If a valid `GROQ_API_KEY` is configured in `.env`, run live inference:
```bash
python -m app.main
```

To launch the interactive web interface:
```bash
streamlit run app/streamlit_app.py
```

---

## 6. Task 1 — Intelligent Ticket Triage

### Capabilities
- Accepts dictionary input with `subject` and `body`, `TicketInput` objects, or raw free-text strings.
- Classifies Product, Product Area, Category (8 classes), and Urgency (`P1`–`P4`).
- Detects documented known issues grounded via deterministic TF-IDF cosine similarity over the Markdown knowledge base.
- Enforces deterministic responder team routing based on business precedence:
  $$\text{P1 / Data Loss} \longrightarrow \text{Specialized Categories} \longrightarrow \text{Security Areas} \longrightarrow \text{Product Teams}$$
- Generates a draft first response for support engineers.

### Python Invocation: Structured Dictionary
```python
from app.triage import triage_ticket

ticket = {
    "subject": "Webhook from CloudSync not reaching Snowflake",
    "body": "Our CloudSync webhooks are not being delivered to Snowflake. We've verified the endpoint is reachable and the secret is correctly configured. Last successful delivery: last week. Failed deliveries since: 9175."
}

result = triage_ticket(ticket)
print(result.model_dump_json(indent=2))
```

### Python Invocation: Raw Free-Text
```python
raw_text = "Users cannot authenticate through Azure AD SSO on WorkflowEngine. Error: INVALID_CONFIGURATION: missing required field 'endpoint'."
result = triage_ticket(raw_text)
print(result.model_dump_json(indent=2))
```

### Representative Output
```json
{
  "ticket_id": "TKT-10002",
  "product": "CloudSync",
  "product_area": "Integrations",
  "category": "Integration",
  "urgency": "P2",
  "reasoning": "The ticket reports recurring webhook delivery failures from CloudSync to Snowflake with over 9,000 failed requests.",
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

## 7. Task 2 — TAM Account Health Briefs

### Capabilities
- Performs exact `account_id` matching against customer records (zero company-name hallucination).
- Filters tickets to a deterministic 90-day window anchored to the dataset reference timestamp (`2026-05-22`).
- Aggregates deterministic signals: Health Status, Usage Trend, Active Seats, Open Tickets, Renewal Date, and NPS.
- Generates 3–5 sentence executive summaries and actionable QBR talking points.
- Extracts structured `AccountRisk` entries requiring verbatim substring quotes (`evidence_quote`) from source tickets.
- Explicitly handles accounts with no 90-day ticket history without fabricating relationships.

### Python Invocation
```python
from app.account_health import summarize_account_health

result = summarize_account_health("ACC-3336")
print(result.model_dump_json(indent=2))
```

### Representative Output
```json
{
  "account_id": "ACC-3336",
  "company": "Omni Consumer Products",
  "tam": "Sarah Chen",
  "plan_tier": "Enterprise",
  "arr_usd": 180000,
  "seats_licensed": 350,
  "seats_active": 42,
  "products": [
    "DataBridge Pro",
    "AnalyticsHub"
  ],
  "health_status": "At Risk",
  "usage_trend": "Inactive",
  "open_tickets": 7,
  "p1_tickets_last_30d": 3,
  "renewal_date": "2026-06-25",
  "executive_summary": "Omni Consumer Products (ACC-3336) is currently in an At Risk state with an Inactive usage trend and 7 open tickets. Recent escalation notes indicate 3 consecutive P1 tickets in the last 30 days and the customer is evaluating competing vendors. Contract renewal is approaching within 90 days, requiring proactive executive intervention.",
  "risks": [
    {
      "risk_type": "Operational",
      "severity": "High",
      "explanation": "DataBridge Pro experiencing severe performance degradation in production.",
      "ticket_id": "TKT-10293",
      "evidence_quote": "DataBridge Pro running extremely slowly for our team"
    },
    {
      "risk_type": "Churn",
      "severity": "Critical",
      "explanation": "Decision maker considering competing vendor evaluation combined with inactive usage trend.",
      "ticket_id": null,
      "evidence_quote": null
    }
  ],
  "talking_points": [
    "Address the recent DataBridge Pro performance degradation in the EU-West region.",
    "Review customer satisfaction drivers and address competing vendor evaluation directly.",
    "Align on renewal timeline and roadmap commitments scheduled within the next 89 days."
  ]
}
```

---

## 8. Streamlit Demo (+5 Bonus UI)

An interactive web interface is provided for non-technical support leads and TAMs:

```bash
streamlit run app/streamlit_app.py
```

### Key UI Features
- **🎫 Ticket Triage Tab**: Submit custom tickets or load pre-configured scenarios (Webhook Failure, SSO Error, Feature Request). Displays product classification, P1–P4 urgency badges, retrieved KB citations, reasoning, and draft first responses.
- **📊 Account Health Tab**: Interactive dropdown selecting from all 50 customer accounts. Displays real-time ARR, seat activity ratios, executive summaries, color-coded risk cards with ticket evidence quotes, and QBR talking points.
- **Offline / Live Toggle**: Includes a sidebar toggle for offline demonstration mode when running without a Groq API key.

---

## 9. Evaluation Harness

The evaluation harness benchmark evaluates 12 comprehensive cases (6 Triage, 6 Account Health) including adversarial urgency phrasing (`T1-06`) and cross-company name mismatch traps (`T2-06`).

### Anti-Gaming & Evaluation Design
- **Answer-Key Decoupling**: Runners receive only the raw input (`ticket` or `account_id`) and have zero access to expected criteria.
- **Independent Grounding**: Validates KB candidates by re-running retrieval and verifying path and section bounds.
- **Zero-Failure Gates**: A case fails if any critical sub-criterion fails, preventing high aggregate scores from masking broken outputs.

### Running Evaluation
```bash
python -c "from app.evaluation import run_evaluation, write_report; report = run_evaluation(evaluation_mode='live'); write_report(report, path='eval/live_eval_report.json')"
```

Reports are stored in:
- `eval/eval_report.json`: Deterministic mock evaluation baseline (12/12 passing).
- `eval/live_eval_report.json`: Measured initial live evaluation benchmark report.

---

## 10. Test Suite

Run the full automated test suite:
```bash
python -m pytest
```

**Verified Test Result**:
```text
============================= 71 passed in 6.37s ==============================
```
All 71 unit and regression tests run 100% offline with zero live API dependencies.

---

## 11. Technical Design Note

Detailed architectural documentation is available in [docs/design_note.md](docs/design_note.md), covering:
1. End-to-end pipeline architecture.
2. Top 3 production failure modes, detection strategies, and mitigations.
3. Concrete latency vs. quality trade-offs (<200ms hard constraint adaptations).
4. Data sensitivity, PII redaction, and egress security controls.
5. Scaling to 10× ticket volume (rate limiting, persistent search indexes, async task workers).
6. Comprehensive evaluation methodology and production roadmap.

---

## 12. Engineering Decisions & Trade-Offs

- **In-Memory TF-IDF vs. Heavy Vector DB**: Selected lightweight TF-IDF over an external vector database. Given the 9 Markdown documents, TF-IDF provides sub-millisecond in-memory cold starts, zero network latency, deterministic retrieval, and zero infrastructure overhead.
- **Constrained LLM with Deterministic Guardrails**: Generative models handle semantic synthesis and drafting, while Python logic strictly enforces SLA routing, 90-day window boundaries, and exact substring quote verification.
- **Exact Account ID Matching**: Binds ticket relationships strictly by `account_id`, preventing company-name or plan-tier heuristics from fabricating relationships.
- **Verbatim Ticket Evidence Verification**: Requires ticket-backed risks to provide exact substring quotes from recent tickets, preventing hallucinated customer claims.

---

## 13. System Limitations

- **External Model Dependency**: Final response text and narrative summaries depend on Groq API availability and token throughput.
- **API Quota Constraints**: Groq free-tier on-demand limits (100,000 Tokens Per Day) can rate limit high-frequency live evaluation batches.
- **Lexical vs. Semantic Retrieval**: TF-IDF matches exact tokens and error codes effectively but cannot capture deep semantic synonym drift without expanded vocabulary dictionaries.
- **Prototype Scope**: Built for the technical assessment over synthetic data; production deployment requires enterprise SSO, client-side PII scrubbing, audit logging, and multi-region LLM provider fallbacks.

---

## 14. Measured Benchmark Results

| Metric | Measured Baseline Result | Status |
|---|:---:|:---:|
| **Task 1 Initial Live Quality Score** | `0.7278` | Measured (`eval/live_eval_report.json`) |
| **Task 2 Initial Live Quality Score** | `0.8403` | Measured (`eval/live_eval_report.json`) |
| **Overall Initial Live Average Score** | `0.7840` | Measured (`eval/live_eval_report.json`) |
| **Unit & Regression Test Suite** | **71 / 71 Passed** | Verified via `pytest` |

*Note: Subsequent prompt and evaluator remediations were validated across all 71 unit/regression tests. A second live run could not complete because the Groq free-tier organization reached its daily 100,000-token quota limit (429 RateLimitError); therefore, the initial measured benchmark remains `0.7840`.*

---

## 15. Submission Artifacts

- **`README.md`**: Master system guide and setup documentation.
- **`docs/design_note.md`**: 644-word technical architectural note.
- **`eval/eval_report.json`**: Baseline mock evaluation report.
- **`eval/live_eval_report.json`**: Measured initial live evaluation benchmark report.
- **`.env.example`**: Configuration template with placeholder credentials.
- **Video Presentation (Loom)**: Walkthrough recording submitted separately via the candidate assessment portal.
