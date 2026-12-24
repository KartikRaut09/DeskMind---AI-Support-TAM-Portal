# Retrieval Comparison Report

Evaluated **124** queries (4 Task 1 known-issue cases + 120 golden tickets mapped to product manuals) using `intfloat/multilingual-e5-small` (local cache, offline).

| Method | Recall@3 | MRR@3 |
| --- | ---: | ---: |
| tfidf | 0.7016 | 0.5403 |
| embeddings | 0.6452 | 0.4140 |
| hybrid | 0.6935 | 0.5511 |

**Winner**: `hybrid` (ranked by MRR@3, then Recall@3).

## Production Decision

Keep **TF-IDF** in `app/retrieval.py` for production: `hybrid` gained only `+0.0108` MRR@3 (`0.5511` vs `0.5403`) while scoring lower on Recall@3 (`0.6935` vs `0.7016`) and adding PyTorch/`sentence-transformers` runtime weight (~2 GB container overhead and model-load latency). `scripts/compare_retrieval.py` remains available to re-benchmark if the corpus grows or a larger model is adopted.
