"""Run repeated evaluation, compute golden-set metrics, save to eval_runs, and write a Markdown report."""

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def main(argv: list[str] | None = None) -> int:
    from app.db.models import Base, EvalRunRecord
    from app.db.session import SessionLocal, engine
    from app.eval.judge import compare_judge_with_human
    from app.eval.metrics import (
        evaluate_golden_predictions,
        load_golden_tickets,
        render_markdown_report,
        summarize_repeated_runs,
    )
    from app.evaluation import run_evaluation
    from scripts.eval_gate import _offline_task1_runner, _offline_task2_runner

    parser = argparse.ArgumentParser(description="Generate DeskMind evaluation report and save to eval_runs.")
    parser.add_argument("--runs", type=int, default=1, help="Number of repeated evaluation runs.")
    parser.add_argument("--offline", action="store_true", help="Use deterministic offline runners (no LLM API).")
    parser.add_argument("--golden", default="eval/golden/tickets_labeled.jsonl", help="Golden tickets JSONL path.")
    parser.add_argument("--predictions", default=None, help="Optional JSONL predictions for golden set.")
    parser.add_argument("--judge-scores", default=None, help="Optional JSON file of judge scores.")
    parser.add_argument("--human-scores", default=None, help="Optional JSON file of human scores.")
    parser.add_argument("--out", default="eval/reports/latest.md", help="Markdown output report path.")
    args = parser.parse_args(argv)

    run_scores: list[float] = []
    for _ in range(max(1, args.runs)):
        if args.offline:
            rep = run_evaluation(
                task1_runner=_offline_task1_runner,
                task2_runner=_offline_task2_runner,
                evaluation_mode="offline_repeated",
            )
        else:
            rep = run_evaluation(evaluation_mode="live_repeated")
        run_scores.append(rep["average_quality_score"])
    run_summary = summarize_repeated_runs(run_scores)

    golden_rows = load_golden_tickets(args.golden)
    if args.predictions:
        preds = [json.loads(line) for line in Path(args.predictions).read_text(encoding="utf-8").splitlines() if line]
    else:
        # Echo golden labels when running offline with no external predictions file (pipeline sanity check only).
        preds = [
            {
                "ticket_id": row["ticket_id"],
                "category": row["category"],
                "urgency": row["urgency"],
                "team": row["team"],
            }
            for row in golden_rows
        ]
    field_metrics = evaluate_golden_predictions(golden_rows, preds)

    judge_agreement = None
    if args.judge_scores and args.human_scores:
        j_scores = json.loads(Path(args.judge_scores).read_text(encoding="utf-8"))
        h_scores = json.loads(Path(args.human_scores).read_text(encoding="utf-8"))
        judge_agreement = compare_judge_with_human(j_scores, h_scores)

    mode = (
        "offline_echo_sanity_check"
        if (args.offline and not args.predictions)
        else ("offline" if args.offline else "live")
    )
    report_md = render_markdown_report(mode, run_summary, field_metrics, judge_agreement=judge_agreement)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report_md + "\n", encoding="utf-8")

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.add(
            EvalRunRecord(
                mode=mode,
                runs=run_summary["runs"],
                mean_score=run_summary["mean"],
                std_score=run_summary["std"],
                metrics={"fields": field_metrics, "judge_agreement": judge_agreement},
            )
        )
        db.commit()

    print(
        f"Wrote {out_path} (runs={run_summary['runs']}, mean={run_summary['mean']:.4f}, std={run_summary['std']:.4f})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
