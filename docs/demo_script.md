# DeskMind v2 — Demo Script (2–3 Minutes)

Target runtime: **2:30–3:00**. Works completely offline with `?demo=true` (no API key required) or live with `LLM_API_KEY` set.

## Setup Before Recording (30 seconds, off-camera)

```bash
alembic upgrade head
uvicorn app.api.main:app --port 8000
```

Keep three things ready:
1. Terminal / HTTP client (or Swagger UI at `http://localhost:8000/docs`).
2. Browser tab showing the latest green GitHub Actions **CI** run on `main`.
3. Browser tab open to the deployed static Web UI: `https://desk-mind-ai-support-tam-portal-ezu.vercel.app/`.

---

## Segment 1 — Problem & Architecture (0:00–0:25)
- **Show:** `README.md` Mermaid diagram and `Decisions & Trade-offs`.
- **Say:** "DeskMind v2 turns raw support tickets into structured triage decisions and account-health briefs. The key design choice is keeping LLMs strictly for classification and drafting, while plain Python enforces schema validation, KB grounding, SLA routing, and verbatim quote checks. I also benchmarked TF-IDF against dense embeddings and kept TF-IDF after `hybrid` only gained `+0.0108` MRR@3."

## Segment 2 — Submit a Ticket & Triage Result (0:25–0:55)
- **Run (Swagger UI or `curl`):**
  ```bash
  curl -s -X POST "http://localhost:8000/triage?demo=true" \
    -H "Content-Type: application/json" \
    -d '{"subject":"Webhook from CloudSync not reaching Snowflake","body":"Our CloudSync webhooks are failing to reach Snowflake with 9175 failed requests."}' | python -m json.tool
  ```
- **Show:** `product`, `category`, `urgency`, `recommended_team` (`Integrations Support`), `known_issue`, `knowledge_base` citation, and `first_response`.
- **Say:** "Here a CloudSync webhook ticket flows through a 6-node LangGraph workflow—`normalize`, `retrieve`, `triage`, `ground_check`, `route`, `review_gate`. Every KB claim is independently re-checked against top-3 retrieved chunks, and SLA routing runs in deterministic Python."

## Segment 3 — Account Health Brief & Verbatim Evidence Quote (0:55–1:25)
- **Run:**
  ```bash
  curl -s "http://localhost:8000/account-health/ACC-3336?demo=true" | python -m json.tool
  ```
- **Show:** `executive_summary`, `risks[0].ticket_id` (`TKT-10293`), verbatim `evidence_quote`, and `talking_points`.
- **Say:** "For TAM briefings, DeskMind joins tickets strictly by exact `account_id` over a fixed 90-day window. Any ticket-backed risk must carry an exact substring quote from that source ticket—preventing fabricated customer claims."

## Segment 4 — Human Review Queue (1:25–1:50)
- **Run:** Submit a `P1` / failed-grounding ticket (or inspect `human_review_queue`):
  ```bash
  python -c "import sqlite3; print(sqlite3.connect('deskmind.db').execute('SELECT ticket_id, reason, status FROM human_review_queue').fetchall())"
  ```
- **Show:** Row(s) queued with reason (`p1_escalation` or `kb_grounding_failed`) and status `pending`.
- **Say:** "Whenever the model asserts a known issue that fails grounding—or flags a `P1` escalation—the LangGraph `review_gate` writes it to `human_review_queue` in SQL instead of sending risky output silently."

## Segment 5 — Knowledge Graph Endpoint (1:50–2:10)
- **Run:**
  ```bash
  curl -s "http://localhost:8000/graph/product/CloudSync" | python -m json.tool
  ```
- **Show:** `affected_accounts` and `kb_sections`.
- **Say:** "DeskMind also builds a NetworkX knowledge graph linking Accounts, Tickets, Products, KB sections, and Teams, exposing affected accounts and documentation sections per product."

## Segment 6 — Green CI Gate & Live Deployed UI (2:10–2:45)
- **Show:**
  1. GitHub Actions CI tab (ruff lint/format, `pytest --cov-fail-under=68`, offline eval regression gate, Docker build).
  2. Live static demo at `https://desk-mind-ai-support-tam-portal-ezu.vercel.app/` (click a preset scenario to show the polished UI).
- **Say:** "Every PR runs lint, tests with a coverage floor, and an offline regression gate. And for instant viewing with zero server cold starts, here is the live static portal deployed on Vercel."
