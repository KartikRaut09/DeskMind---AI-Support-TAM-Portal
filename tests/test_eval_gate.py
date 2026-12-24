import json

from scripts.eval_gate import check_thresholds, main

THRESHOLDS = {
    "min_average_score": 0.784,
    "min_task1_average_score": 0.7278,
    "min_task2_average_score": 0.8403,
    "critical_cases": {"T1-06": 0.8, "T2-04": 1.0, "T2-06": 1.0},
}


def _make_report(avg=0.9, t1=0.9, t2=0.9, scores=None):
    scores = scores or {"T1-06": 1.0, "T2-04": 1.0, "T2-06": 1.0}
    return {
        "average_quality_score": avg,
        "task1_average_quality_score": t1,
        "task2_average_quality_score": t2,
        "results": [{"test_id": cid, "quality_score": sc} for cid, sc in scores.items()],
    }


def test_check_thresholds_passes_at_exact_baseline():
    report = _make_report(avg=0.784, t1=0.7278, t2=0.8403, scores={"T1-06": 0.8, "T2-04": 1.0, "T2-06": 1.0})
    assert check_thresholds(report, THRESHOLDS) == []


def test_check_thresholds_fails_below_overall_average():
    failures = check_thresholds(_make_report(avg=0.70), THRESHOLDS)
    assert any("average_quality_score" in msg for msg in failures)


def test_check_thresholds_fails_below_task_average():
    failures = check_thresholds(_make_report(t1=0.50, t2=0.60), THRESHOLDS)
    assert any("task1_average_quality_score" in msg for msg in failures)
    assert any("task2_average_quality_score" in msg for msg in failures)


def test_check_thresholds_fails_on_low_or_missing_critical_case():
    low = check_thresholds(_make_report(scores={"T1-06": 0.5, "T2-04": 1.0}), THRESHOLDS)
    assert any("T1-06" in msg for msg in low)
    assert any("T2-06" in msg and "missing" in msg for msg in low)


def test_cli_fails_with_exit_code_1_for_failing_report(tmp_path):
    report_path = tmp_path / "bad.json"
    thresholds_path = tmp_path / "thresholds.json"
    report_path.write_text(json.dumps(_make_report(avg=0.5)), encoding="utf-8")
    thresholds_path.write_text(json.dumps(THRESHOLDS), encoding="utf-8")
    assert main(["--report", str(report_path), "--thresholds", str(thresholds_path)]) == 1


def test_cli_run_offline_passes_against_repo_thresholds(tmp_path):
    report_path = tmp_path / "offline.json"
    assert main(["--run-offline", "--report", str(report_path)]) == 0
    assert report_path.exists()
