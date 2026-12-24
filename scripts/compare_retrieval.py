"""Benchmark TF-IDF vs dense embeddings vs hybrid retrieval on real DeskMind data (offline).

Optional benchmark-only script: requires `sentence-transformers` (not in requirements.txt or API runtime).
"""

import sys
from pathlib import Path

from sklearn.metrics.pairwise import cosine_similarity

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def _rank_metrics(ranked_paths: list[str], expected_paths: set[str]) -> tuple[float, float]:
    hit = 1.0 if any(path in expected_paths for path in ranked_paths) else 0.0
    rr = 0.0
    for idx, path in enumerate(ranked_paths, start=1):
        if path in expected_paths:
            rr = 1.0 / idx
            break
    return hit, rr


def _product_slug(product: str) -> str:
    return product.lower().replace(" ", "")


def main() -> int:
    from sentence_transformers import SentenceTransformer

    from app.eval.metrics import load_golden_tickets
    from app.evaluation import TASK1_CASES
    from app.retrieval import build_kb_index

    chunks, vectorizer, tfidf_matrix = build_kb_index()
    texts = [chunk["content"] for chunk in chunks]
    model_name = "intfloat/multilingual-e5-small"
    model = SentenceTransformer(model_name, local_files_only=True)
    emb_matrix = model.encode([f"passage: {t}" for t in texts], normalize_embeddings=True)

    golden = load_golden_tickets("eval/golden/tickets_labeled.jsonl")
    # Build product-manual ground truth plus the 4 known-issue Task 1 cases.
    from app.data import load_tickets

    tickets_by_id = {t["ticket_id"]: t for t in load_tickets()}
    eval_items: list[tuple[str, set[str]]] = []
    for case in TASK1_CASES:
        if case["expected"]["kb_paths"]:
            t = tickets_by_id[case["ticket_id"]]
            eval_items.append((f"{t['subject']}\n{t['body']}", set(case["expected"]["kb_paths"])))
    for row in golden:
        slug = _product_slug(row["product"])
        expected = {c["path"] for c in chunks if slug in c["path"].lower().replace("-", "")}
        if expected:
            eval_items.append((f"{row['subject']}\n{row['body']}", expected))

    totals = {"tfidf": [0.0, 0.0], "embeddings": [0.0, 0.0], "hybrid": [0.0, 0.0]}
    for query, expected_paths in eval_items:
        tfidf_scores = cosine_similarity(vectorizer.transform([query]), tfidf_matrix).ravel()
        q_emb = model.encode([f"query: {query}"], normalize_embeddings=True)
        emb_scores = (emb_matrix @ q_emb.T).ravel()
        hybrid_scores = 0.5 * tfidf_scores + 0.5 * emb_scores

        for name, scores in (("tfidf", tfidf_scores), ("embeddings", emb_scores), ("hybrid", hybrid_scores)):
            top_idx = scores.argsort()[::-1][:3]
            ranked = [chunks[i]["path"] for i in top_idx]
            hit, rr = _rank_metrics(ranked, expected_paths)
            totals[name][0] += hit
            totals[name][1] += rr

    n = len(eval_items)
    lines = [
        "# Retrieval Comparison Report",
        "",
        f"Evaluated **{n}** queries (4 Task 1 known-issue cases + {n - 4} golden tickets mapped to product manuals) "
        f"using `{model_name}` (local cache, offline).",
        "",
        "| Method | Recall@3 | MRR@3 |",
        "| --- | ---: | ---: |",
    ]
    for name in ("tfidf", "embeddings", "hybrid"):
        recall3 = totals[name][0] / n
        mrr3 = totals[name][1] / n
        lines.append(f"| {name} | {recall3:.4f} | {mrr3:.4f} |")

    best = max(totals, key=lambda k: (totals[k][1], totals[k][0]))
    lines.extend(["", f"**Winner**: `{best}` (ranked by MRR@3, then Recall@3).", ""])
    out = Path("docs/retrieval_comparison.md")
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
