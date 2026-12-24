"""Classification metrics, repeated-run aggregation, and Markdown report rendering."""

import json
import statistics
from pathlib import Path

from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

FIELDS = ("category", "urgency", "team")


def load_golden_tickets(path: str | Path = "eval/golden/tickets_labeled.jsonl") -> list[dict]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def compute_classification_metrics(y_true: list[str], y_pred: list[str], labels: list[str] | None = None) -> dict:
    classes = labels if labels is not None else sorted(set(y_true) | set(y_pred))
    precision, recall, f1, support = precision_recall_fscore_support(y_true, y_pred, labels=classes, zero_division=0)
    per_class = {
        label: {
            "precision": round(float(p), 4),
            "recall": round(float(r), 4),
            "f1": round(float(f), 4),
            "support": int(s),
        }
        for label, p, r, f, s in zip(classes, precision, recall, f1, support)
    }
    macro_f1 = round(float(sum(f1) / len(f1)), 4) if len(f1) else 0.0
    matrix = confusion_matrix(y_true, y_pred, labels=classes).tolist()
    return {
        "labels": classes,
        "per_class": per_class,
        "macro_f1": macro_f1,
        "confusion_matrix": matrix,
    }


def evaluate_golden_predictions(golden_rows: list[dict], predictions: list[dict]) -> dict:
    pred_by_id = {row["ticket_id"]: row for row in predictions}
    result: dict[str, dict] = {}
    for field in FIELDS:
        y_true = [row[field] for row in golden_rows]
        y_pred = [pred_by_id[row["ticket_id"]][field] for row in golden_rows]
        result[field] = compute_classification_metrics(y_true, y_pred)
    return result


def summarize_repeated_runs(scores: list[float]) -> dict:
    if not scores:
        return {"runs": 0, "mean": 0.0, "std": 0.0}
    mean_val = statistics.mean(scores)
    std_val = statistics.stdev(scores) if len(scores) > 1 else 0.0
    return {"runs": len(scores), "mean": round(float(mean_val), 4), "std": round(float(std_val), 4)}


def render_markdown_report(
    mode: str,
    run_summary: dict,
    field_metrics: dict,
    judge_agreement: dict | None = None,
) -> str:
    lines = [
        "# DeskMind Evaluation Report",
        "",
        f"- **Mode**: `{mode}`",
        f"- **Runs**: {run_summary['runs']}",
        f"- **Overall Mean ± Std**: `{run_summary['mean']:.4f}` ± `{run_summary['std']:.4f}`",
        "",
        "## Golden-Set Classification Metrics",
        "",
        "> Note: labels in `eval/golden/tickets_labeled.jsonl` are drafted and marked `needs human review`.",
        "",
    ]
    for field in FIELDS:
        metrics = field_metrics[field]
        lines.extend(
            [
                f"### {field.title()} (Macro F1: `{metrics['macro_f1']:.4f}`)",
                "",
                "| Class | Precision | Recall | F1 | Support |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for label, stats in metrics["per_class"].items():
            lines.append(
                f"| {label} | {stats['precision']:.4f} | {stats['recall']:.4f} | "
                f"{stats['f1']:.4f} | {stats['support']} |"
            )
        lines.append("")

    if judge_agreement is not None:
        lines.extend(
            [
                "## LLM-as-Judge Agreement vs Human Scores",
                "",
                f"- **Samples compared**: {judge_agreement['count']}",
                f"- **Exact agreement**: `{judge_agreement['exact_agreement']:.4f}`",
                f"- **Within-1 agreement**: `{judge_agreement['within_one_agreement']:.4f}`",
                f"- **Mean absolute error**: `{judge_agreement['mae']:.4f}`",
                "",
            ]
        )
    return "\n".join(lines)
