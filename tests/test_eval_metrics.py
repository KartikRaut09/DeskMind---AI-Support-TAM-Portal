import pytest

from app.eval.judge import compare_judge_with_human, score_response_with_judge
from app.eval.metrics import (
    compute_classification_metrics,
    evaluate_golden_predictions,
    load_golden_tickets,
    render_markdown_report,
    summarize_repeated_runs,
)


def test_golden_set_has_at_least_100_rows_marked_for_review():
    rows = load_golden_tickets("eval/golden/tickets_labeled.jsonl")
    assert len(rows) >= 100
    assert all(row["review_status"] == "needs human review" for row in rows)
    for row in rows:
        assert {"ticket_id", "subject", "body", "category", "urgency", "team"}.issubset(row.keys())


def test_compute_classification_metrics_matches_hand_calculation():
    # Binary classes A, B:
    # A: TP=2, FP=1, FN=1 -> P=2/3, R=2/3, F1=2/3
    # B: TP=1, FP=1, FN=1 -> P=1/2, R=1/2, F1=1/2
    y_true = ["A", "A", "A", "B", "B"]
    y_pred = ["A", "A", "B", "B", "A"]

    result = compute_classification_metrics(y_true, y_pred, labels=["A", "B"])

    assert result["per_class"]["A"]["precision"] == pytest.approx(2 / 3, abs=1e-4)
    assert result["per_class"]["A"]["recall"] == pytest.approx(2 / 3, abs=1e-4)
    assert result["per_class"]["A"]["f1"] == pytest.approx(2 / 3, abs=1e-4)
    assert result["per_class"]["B"]["precision"] == pytest.approx(0.5, abs=1e-4)
    assert result["per_class"]["B"]["recall"] == pytest.approx(0.5, abs=1e-4)
    assert result["per_class"]["B"]["f1"] == pytest.approx(0.5, abs=1e-4)
    assert result["macro_f1"] == pytest.approx((2 / 3 + 0.5) / 2, abs=1e-4)
    assert result["confusion_matrix"] == [[2, 1], [1, 1]]


def test_evaluate_golden_predictions_and_markdown_report():
    golden = [
        {"ticket_id": "T1", "category": "Bug", "urgency": "P2", "team": "Technical Support"},
        {"ticket_id": "T2", "category": "Billing", "urgency": "P3", "team": "Billing Support"},
    ]
    preds = [
        {"ticket_id": "T1", "category": "Bug", "urgency": "P2", "team": "Technical Support"},
        {"ticket_id": "T2", "category": "Billing", "urgency": "P2", "team": "Billing Support"},
    ]
    fields = evaluate_golden_predictions(golden, preds)
    assert fields["category"]["macro_f1"] == 1.0
    assert fields["urgency"]["macro_f1"] < 1.0
    md = render_markdown_report(
        "offline",
        summarize_repeated_runs([0.8, 0.9, 1.0]),
        fields,
        judge_agreement={"count": 2, "exact_agreement": 0.5, "within_one_agreement": 1.0, "mae": 0.5},
    )
    assert "Macro F1" in md
    assert "LLM-as-Judge Agreement" in md


def test_summarize_repeated_runs():
    summary = summarize_repeated_runs([0.8, 0.9, 1.0])
    assert summary["runs"] == 3
    assert summary["mean"] == pytest.approx(0.9, abs=1e-4)
    assert summary["std"] == pytest.approx(0.1, abs=1e-4)
    assert summarize_repeated_runs([0.75]) == {"runs": 1, "mean": 0.75, "std": 0.0}
    assert summarize_repeated_runs([]) == {"runs": 0, "mean": 0.0, "std": 0.0}


def test_judge_rubric_and_human_agreement():
    score = score_response_with_judge(
        {"subject": "Slow dashboard", "body": "Takes 30s."},
        "We are investigating the slow dashboard issue.",
        "Performance guide",
        lambda _p: '{"accuracy": 4, "groundedness": 5, "tone": 4, "rationale": "Clear and grounded."}',
    )
    assert score.accuracy == 4
    assert score.groundedness == 5

    agreement = compare_judge_with_human(
        [{"accuracy": 4, "groundedness": 5, "tone": 4}, {"accuracy": 3, "groundedness": 4, "tone": 5}],
        [{"accuracy": 4, "groundedness": 4, "tone": 4}, {"accuracy": 5, "groundedness": 4, "tone": 4}],
    )
    # Diffs: [0, 1, 0, 2, 0, 1] -> exact=3/6=0.5, within_1=5/6=0.8333, mae=4/6=0.6667
    assert agreement["count"] == 2
    assert agreement["exact_agreement"] == pytest.approx(0.5, abs=1e-4)
    assert agreement["within_one_agreement"] == pytest.approx(5 / 6, abs=1e-4)
    assert agreement["mae"] == pytest.approx(4 / 6, abs=1e-4)

    with pytest.raises(ValueError):
        compare_judge_with_human([{"accuracy": 4, "groundedness": 4, "tone": 4}], [])
