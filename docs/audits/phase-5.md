# Phase 5 Audit Report – LangGraph Workflow, Knowledge Graph, Retrieval, Cache

Branch: `phase-5-workflow` (branched from `phase-4-eval` at `697ffcc`)

## 1. Inventory

- Added: `app/workflow.py`, `app/graph.py`, `app/cache.py`, `alembic/versions/0003_human_review_queue.py`, `scripts/compare_retrieval.py`, `docs/retrieval_comparison.md`, `tests/test_phase5.py`, `docs/audits/phase-5.md`
- Modified: `app/config.py`, `app/db/models.py`, `app/retrieval.py`, `app/api/main.py`, `tests/test_api.py`, `requirements.txt`, `pyproject.toml`, `.env.example`

## 2. Findings and Fixes

| Finding | Fix |
| --- | --- |
| `app/workflow.py` imported `_call_openai` directly, bypassing `monkeypatch.setattr("app.triage._call_openai", ...)` in existing API tests | Switched `workflow.py` to reference `triage_module._call_openai` and helpers through the module object. |
| Local HuggingFace `all-MiniLM-L6-v2` cache had no weights file (`AttributeError: 'NoneType' object has no attribute 'endswith'`) | Switched `scripts/compare_retrieval.py` to the complete local `intfloat/multilingual-e5-small` cache and re-ran cleanly offline. |
| `deptry` flagged `DEP003` for `sentence_transformers` imported only in `scripts/compare_retrieval.py` | Documented `sentence_transformers` under `DEP003` ignores as a benchmark-only dependency so API/Docker stay free of PyTorch bloat. |

## 3. Retrieval Comparison Summary (`docs/retrieval_comparison.md`)

Evaluated **124 queries** offline with `intfloat/multilingual-e5-small`:

| Method | Recall@3 | MRR@3 |
| --- | ---: | ---: |
| `tfidf` | `0.7016` | `0.5403` |
| `embeddings` | `0.6452` | `0.4140` |
| `hybrid` | `0.6935` | `0.5511` |

Decision: keep **TF-IDF** in `app/retrieval.py` (`hybrid` added only `+0.0108` MRR@3 while scoring lower on Recall@3 and requiring ~2 GB PyTorch/model overhead).

## 4. Extra Phase 5 Checks

- LangGraph `StateGraph` (`normalize -> retrieve -> triage -> ground_check -> route -> review_gate`) with `MemorySaver` checkpointer is wired into `POST /triage`, enqueues `HumanReviewRecord` rows on failed KB grounding or `P1` escalation, and has **100% coverage**.
- NetworkX knowledge graph contains all 5 node types (`Account`, `Ticket`, `Product`, `KBSection`, `Team`) and exposes `GET /graph/product/{product}` (`accounts_affected_by_product`, `kb_sections_for_product`).
- Optional Redis cache (`OptionalRedisCache`, disabled no-op when `REDIS_URL` is empty) is wired into `retrieve_kb()` and tested with an in-memory fake client; a live Redis server was not started locally.

## 5. Final Check Outputs

```text
$ ruff format --check .
58 files already formatted
(exit 0)

$ ruff check .
All checks passed!
(exit 0)

$ vulture app tests scripts --min-confidence 80
(no output, exit 0)

$ deptry .
Scanning 25 files...
Success! No dependency issues found.
(exit 0)

$ pytest --cov=app --cov-report=term-missing --cov-fail-under=68
96 passed, 1 warning in 24.19s
Required test coverage of 68% reached. Total coverage: 79.53%
(exit 0)
```
