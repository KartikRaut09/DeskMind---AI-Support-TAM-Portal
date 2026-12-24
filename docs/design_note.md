# DeskMind — Architecture & System Design Note

## 1. System Overview
This project implements an enterprise-grade AI product-support system integrating deterministic logic with LLM inference. Built in Python 3.10, the pipeline consumes JSON ticket and account datasets, indexes Markdown product knowledge bases, and queries an OpenAI-compatible LLM endpoint configured via `LLM_API_KEY`, `LLM_MODEL`, and `LLM_BASE_URL` (defaulting to Google Gemini `gemini-3.6-flash`). Deterministic pre- and post-processing bound LLM behavior: candidate context is fetched via TF-IDF cosine similarity, outputs are validated against strict Pydantic schemas in JSON Object mode, ticket routing is enforced through precedence rules, and account health signals are computed deterministically before narrative synthesis.

## 2. Task 1: Intelligent Ticket Triage
Incoming tickets are triaged into structured attributes: product, product area, category, urgency (P1–P4), reasoning, known-issue match, and draft first response. 

Deterministic routing is executed *after* LLM categorization rather than relying on unstructured generative dispatch. This ensures compliance with organizational SLA policies. The routing hierarchy applies strict precedence:
1. **Critical Support:** P1 urgency or Data Loss category.
2. **Specialized Queues:** Specialized categories (e.g., Integration → Integrations Support, Billing → Billing Support).
3. **Security Support:** Cross-cutting security product areas (Authentication, SSO, SSO Configuration, Key Management, Encryption).
4. **Product-Specific Fallback:** Dedicated product queues (e.g., WorkflowEngine Support) or general Technical Support.

Urgency classification separates feature enhancements from operational disruptions. Large user counts or urgent phrasing ("ASAP", "urgently need") alone do not escalate non-breaking feature requests above P4.

## 3. Task 2: TAM Account Health Briefs
The account health pipeline generates actionable briefs for Technical Account Managers:
- **Scope & Windowing:** Evaluates accounts strictly by exact `account_id`. The 90-day ticket window is anchored deterministically to the dataset's maximum ticket timestamp (`2026-05-22`), preventing wall-clock time drift.
- **Signals & Risk Generation:** Deterministic account signals (NPS, login recency, usage trend, open ticket count, renewal date) are combined with recent ticket context.
- **Evidence Integrity:** Risks are partitioned into account-level risks (`ticket_id = null, evidence_quote = null`) and ticket-backed risks. When recent operational incidents exist, `evidence_quote` must be a verbatim substring from the source ticket.
- **Missing Relationships:** If an account has no tickets in the 90-day window, the system explicitly acknowledges missing ticket history rather than hallucinating associations by company name.

## 4. Knowledge-Base Retrieval
Knowledge bases are structured Markdown manuals chunked at heading boundaries (`#`, `##`, `###`) to preserve section context. Chunks are converted into TF-IDF vector representations and scored against ticket text via cosine similarity to return top-k matches (`k=3`). This lightweight lexical approach was chosen to eliminate heavy external vector database dependencies, enable zero-latency in-memory cold starts, and provide 100% deterministic, inspectable retrieval.

## 5. Evaluation Harness & Results
The evaluation harness tests 12 live benchmark cases (6 Triage, 6 Account Health) covering edge cases, conflicting account signals, and adversarial urgency traps. Scores are computed across weighted sub-criteria with critical zero-failure gates.

- **Initial Live Run (`llama-3.3-70b-versatile`):** Achieved an overall quality score of **0.7840** (Task 1: **0.7278**, Task 2: **0.8403**; 3/12 passed at zero-failure threshold).
- **Unit & Regression Suite:** **71/71 tests passing** in pytest, covering answer-key decoupling, anti-gaming safeguards, semantic equivalence, and schema constraints.
- **Second Live Evaluation:** Could not complete because the configured Groq organization reached its on-demand 100,000-token daily quota limit (429 RateLimitError).

## 6. Failure Handling & Validation Safeguards
Strict validation prevents model hallucination:
- **Pydantic Validation:** Rejects malformed JSON, schema deviations, and invalid enum literals.
- **Anti-Hallucination Gates:** Rejects fabricated KB paths/sections not in top-k chunks, mismatched ticket IDs, out-of-window ticket references, and modified quotes.
- **Schema Contracts:** Enforces mutual presence of `ticket_id` and `evidence_quote` on ticket-backed risks.

## 7. Production Failure Modes
1. **Incorrect LLM Classification / Urgency Escalation**:
   - *Failure*: Model misinterprets urgent customer phrasing ("ASAP") on a feature request as a P1/P2 operational incident.
   - *Detection*: Discrepancy between issue category (`Feature Request`) and assigned urgency (`P1/P2`) during deterministic post-validation.
   - *Mitigation*: Prompt few-shot negative constraints combined with deterministic guardrails that clamp feature requests to P3/P4 unless active data loss occurs.
2. **Knowledge-Base Retrieval Mismatch & Insufficient Grounding**:
   - *Failure*: TF-IDF ranks a tangentially relevant document section or misses an unindexed synonym.
   - *Detection*: Evaluator independently executes `retrieve_kb()` and verifies candidate chunks against top-$k$ paths and scores.
   - *Mitigation*: Candidate thresholding (`KNOWN_ISSUE_MIN_SCORE = 0.20`) and model instructions requiring explicit section alignment before asserting `known_issue: true`.
3. **Fabricated Account Risk or Evidence Quoting**:
   - *Failure*: Generative narrative asserts an incident that did not occur in the 90-day window or modifies a ticket quote.
   - *Detection*: Exact substring membership testing of `evidence_quote` in the account's recent 90-day ticket corpus.
   - *Mitigation*: Pydantic validator rejects any `AccountRisk` with unverified `ticket_id` or non-verbatim quotes, nullifying hallucinated references.

## 8. Latency vs. Quality Trade-Off
A key trade-off was selecting in-memory TF-IDF lexical retrieval over a heavy embedding and vector-database pipeline. This eliminates external network hops and vector DB index latency, keeping cold-start latency under 10ms for the synthetic documentation corpus at the cost of semantic synonym matching.

**What changes if latency is the hard constraint (<200ms end-to-end)?**
- **In-Memory Precomputed Indexing**: Build and cache TF-IDF / BM25 sparse matrices in RAM at worker startup rather than re-tokenizing dynamically.
- **Distilled / Smaller Models**: Switch from 70B parameter models to quantized 8B models (e.g. `llama-3.1-8b-instant`) or speculative decoding.
- **Payload Truncation & Chunk Capping**: Reduce retrieved context from top-$3$ to top-$1$ chunk, reducing prompt token count by ~60%.
- **Async Streaming & Caching**: Cache common issue classifications by hash and process heavy TAM summaries asynchronously via worker queues.

## 9. Data Sensitivity & PII Protection
In enterprise customer support, tickets and account records frequently contain Personally Identifiable Information (PII) including employee names, email addresses, phone numbers, and internal endpoint secrets.

- **Minimization & Egress Controls**: Only required ticket text (`subject`, `body`) and relevant metadata are passed to LLM prompts. Internal database keys and credentials are never included.
- **Secret Hygiene**: API credentials are loaded strictly from environment variables (`.env`) and excluded from repository commits.
- **Production Roadmap**: Production deployments require client-side PII scrubbing (e.g., Microsoft Presidio / regex redaction for IPs, emails, and tokens) before external API egress, combined with TLS in transit, AES-256 encryption at rest, strict tenant role-based access controls (RBAC), audit logging, and zero-data-retention agreements with LLM API vendors. Note that the dataset used herein is entirely synthetic.

## 10. Scaling to 10× Ticket Volume
At 10× volume (~5,000 daily tickets and concurrent TAM requests), several architectural bottlenecks emerge:

**What Breaks First**:
1. **Synchronous LLM API Quotas & Rate Limits**: Free-tier / on-demand rate limits (TPM/TPD) are exceeded quickly, causing HTTP 429 errors.
2. **Synchronous Request Latency**: Blocking HTTP calls during ticket ingestion back up HTTP threads.
3. **Repeated In-Memory Corpus Vectorization**: Recomputing vector representations per process increases CPU load.

**Scaling Architecture**:
- **Asynchronous Task Queues**: Decouple ingestion from inference using Celery / Redis or SQS worker pools.
- **Persistent Retrieval Index**: Pre-index Markdown corpora into a centralized sparse/dense search service (Elasticsearch / Qdrant) with cached vector representations.
- **Rate-Limiting & Provider Fallback**: Token-bucket throttling with automatic failover across multi-region endpoints and secondary LLM providers.
- **Observability**: OpenTelemetry tracing for prompt tokens, TTFT (time-to-first-token), and daily continuous automated evaluation pipelines.
