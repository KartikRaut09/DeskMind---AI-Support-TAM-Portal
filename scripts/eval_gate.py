"""Run offline evaluation (optional) and enforce score thresholds from eval/thresholds.json."""

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

_TASK1_STUBS = {
    "TKT-10042": (
        "WorkflowEngine",
        "Error Handling",
        "Bug",
        "P2",
        True,
        "troubleshooting/authentication-sso.md",
        "Troubleshooting: Authentication & SSO > New Users Cannot Authenticate via SSO",
        "Ticket TKT-10042 describes SSO authentication errors in WorkflowEngine.",
        "We reviewed your sso authenticate issue and will help you resolve the authentication error.",
    ),
    "TKT-10002": (
        "CloudSync",
        "Integrations",
        "Integration",
        "P2",
        True,
        "troubleshooting/performance-and-integrations.md",
        "Troubleshooting: Integration Issues > Snowflake Integration: Common Issues",
        "Ticket TKT-10002 concerns webhook snowflake timeouts.",
        "We analyzed your webhook snowflake integration issue and will follow up shortly.",
    ),
    "TKT-10013": (
        "SecureVault",
        "Billing",
        "Billing",
        "P3",
        True,
        "billing/billing-and-plans.md",
        "Billing & Plans — Reference Guide > How Seat Billing Works",
        "Ticket TKT-10013 asks about invoice seat adjustments.",
        "We received your invoice seat billing question and are processing your request.",
    ),
    "TKT-10008": (
        "CloudSync",
        "Bandwidth Limits",
        "Performance",
        "P2",
        True,
        "products/cloudsync.md",
        "CloudSync — Product Reference > Core Modules > Permissions",
        "Ticket TKT-10008 reports slow performance and bandwidth limits.",
        "We are addressing your performance slow bandwidth issue.",
    ),
    "TKT-10000": (
        "DataBridge Pro",
        "Data Ingestion",
        "Feature Request",
        "P4",
        False,
        None,
        None,
        "Ticket TKT-10000 requests a bulk archive feature for DataBridge Pro.",
        "Thank you for suggesting bulk archive ingestion features.",
    ),
    "TKT-10001": (
        "AnalyticsHub",
        "Data Sources",
        "Feature Request",
        "P4",
        False,
        None,
        None,
        "Ticket TKT-10001 requests bulk batch data export.",
        "We logged your request for bulk batch data source exports.",
    ),
}

_TASK2_STUBS = {
    "ACC-3336": (
        "Account ACC-3336 shows clear operational risk signals in recent support tickets. "
        "Escalation notes and unresolved work require TAM follow-up. "
        "The TAM should schedule a sync before renewal.",
        [
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": "Operational ticket evidence from TKT-10293 requires TAM follow-up.",
                "ticket_id": "TKT-10293",
                "evidence_quote": "DataBridge Pro running extremely slowly for our team",
            },
            {
                "risk_type": "Operational",
                "severity": "Medium",
                "explanation": "Account escalation notes are present and recent unresolved work is open.",
                "ticket_id": None,
                "evidence_quote": None,
            },
        ],
    ),
    "ACC-7397": (
        "Account ACC-7397 shows elevated open ticket volume and P1 activity. "
        "Recent ticket TKT-10047 highlights integration friction. "
        "The TAM should review escalation ownership promptly.",
        [
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": "Integration issue reported in recent ticket TKT-10047.",
                "ticket_id": "TKT-10047",
                "evidence_quote": "Integration issue: AnalyticsHub + Azure AD",
            },
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": "Account record shows open ticket volume, p1 tickets, and escalation notes.",
                "ticket_id": None,
                "evidence_quote": None,
            },
        ],
    ),
    "ACC-4654": (
        "Account ACC-4654 has observable health risks but no matching ticket history in the last 90 days. "
        "The deterministic account signals were thoroughly reviewed. "
        "The TAM should verify current engagement.",
        [
            {
                "risk_type": "Usage",
                "severity": "High",
                "explanation": "Account usage trend is inactive with low NPS detractor score.",
                "ticket_id": None,
                "evidence_quote": None,
            }
        ],
    ),
    "ACC-3033": (
        "Account ACC-3033 has open ticket counters but no matching ticket history in the last 90 days. "
        "The deterministic account signals were thoroughly reviewed. "
        "The TAM should confirm account status.",
        [
            {
                "risk_type": "Operational",
                "severity": "Medium",
                "explanation": "Account record shows open ticket volume despite no matching ticket history in window.",
                "ticket_id": None,
                "evidence_quote": None,
            }
        ],
    ),
    "ACC-1785": (
        "Account ACC-1785 shows P1 ticket activity, escalation notes, and stale logins. "
        "Recent ticket TKT-10112 reports a critical CloudSync issue. "
        "The TAM should schedule immediate follow-up.",
        [
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": "Critical CloudSync issue reported in TKT-10112.",
                "ticket_id": "TKT-10112",
                "evidence_quote": "We're experiencing a critical issue with CloudSync.",
            },
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": "Account record shows p1 tickets, escalation notes, and stale login activity.",
                "ticket_id": None,
                "evidence_quote": None,
            },
        ],
    ),
    "ACC-5748": (
        "Account ACC-5748 shows elevated open ticket volume and performance latency. "
        "Recent ticket TKT-10197 reports Key Management slowness. "
        "The TAM should align support engineering follow-up.",
        [
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": "Key Management slowness reported in TKT-10197.",
                "ticket_id": "TKT-10197",
                "evidence_quote": "Our Key Management dashboard in SecureVault is now taking over 76 seconds to load.",
            },
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": "Account record shows open ticket volume and operational ticket evidence.",
                "ticket_id": None,
                "evidence_quote": None,
            },
        ],
    ),
}


def _offline_task1_runner(ticket: dict):
    from app.schemas import TriageLLMResult
    from app.triage import triage_ticket

    product, area, category, urgency, known_issue, path, section, reasoning, response = _TASK1_STUBS[
        ticket["ticket_id"]
    ]

    def _stub_llm(_prompt: str) -> TriageLLMResult:
        return TriageLLMResult(
            product=product,
            product_area=area,
            category=category,
            urgency=urgency,
            reasoning=reasoning,
            known_issue=known_issue,
            knowledge_base={
                "matched": known_issue,
                "path": path,
                "section": section,
                "score": 0.35 if known_issue else None,
            },
            first_response=response,
        )

    return triage_ticket(ticket, llm_call=_stub_llm)


def _offline_task2_runner(account_id: str):
    from app.account_health import summarize_account_health
    from app.schemas import AccountHealthLLMResult

    summary, risks = _TASK2_STUBS[account_id]

    def _stub_llm(_prompt: str) -> AccountHealthLLMResult:
        return AccountHealthLLMResult(
            executive_summary=summary,
            risks=risks,
            talking_points=[f"Review identified risk factors for {account_id}."],
        )

    return summarize_account_health(account_id, llm_call=_stub_llm)


def check_thresholds(report: dict, thresholds: dict) -> list[str]:
    failures: list[str] = []

    checks = [
        ("average_quality_score", "min_average_score"),
        ("task1_average_quality_score", "min_task1_average_score"),
        ("task2_average_quality_score", "min_task2_average_score"),
    ]
    for report_key, threshold_key in checks:
        actual = report.get(report_key, 0.0)
        minimum = thresholds[threshold_key]
        if actual < minimum:
            failures.append(f"{report_key}={actual:.4f} < threshold {minimum:.4f}")

    results_by_id = {item["test_id"]: item for item in report.get("results", [])}
    for case_id, min_score in thresholds.get("critical_cases", {}).items():
        case_result = results_by_id.get(case_id)
        if case_result is None:
            failures.append(f"critical case {case_id} missing from report")
            continue
        score = case_result.get("quality_score", 0.0)
        if score < min_score:
            failures.append(f"critical case {case_id} score={score:.4f} < threshold {min_score:.4f}")

    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check DeskMind evaluation report against thresholds.")
    parser.add_argument("--report", default="eval/eval_report.json", help="Path to evaluation report JSON.")
    parser.add_argument("--thresholds", default="eval/thresholds.json", help="Path to thresholds JSON.")
    parser.add_argument(
        "--run-offline",
        action="store_true",
        help="Run the offline evaluation pipeline first and write the result to --report.",
    )
    args = parser.parse_args(argv)

    if args.run_offline:
        from app.evaluation import run_evaluation, write_report

        report = run_evaluation(
            task1_runner=_offline_task1_runner,
            task2_runner=_offline_task2_runner,
            evaluation_mode="mock_validation",
        )
        write_report(report, path=args.report)
    else:
        report = json.loads(Path(args.report).read_text(encoding="utf-8"))

    thresholds = json.loads(Path(args.thresholds).read_text(encoding="utf-8"))
    failures = check_thresholds(report, thresholds)

    if failures:
        print("EVAL GATE FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(
        f"EVAL GATE PASSED: avg={report['average_quality_score']:.4f}, "
        f"task1={report['task1_average_quality_score']:.4f}, "
        f"task2={report['task2_average_quality_score']:.4f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
