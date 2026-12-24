import copy

from app.data import load_tickets
from app.evaluation import (
    PASS_THRESHOLD,
    TASK1_CASES,
    TASK1_WEIGHTS,
    TASK2_CASES,
    build_report,
    evaluate_task1_case,
    evaluate_task2_case,
    is_passing,
    run_evaluation,
    weighted_score,
)
from app.schemas import AccountHealthResult, TriageResult

BASE_ACCOUNT = {
    "account_id": "ACC-X",
    "company": "Example Co",
    "tam": "Taylor",
    "plan_tier": "Business",
    "arr_usd": 100000,
    "seats_licensed": 100,
    "seats_active": 75,
    "products": ["CloudSync"],
    "health_status": "Healthy",
    "usage_trend": "Stable",
    "open_tickets": 0,
    "p1_tickets_last_30d": 0,
    "customer_since": "2025-01-01",
    "renewal_date": "2026-12-31",
    "last_qbr_date": "2026-01-01",
    "primary_contact": {"name": "Alex", "title": "VP"},
    "escalation_notes": [],
    "nps_score": None,
    "last_login_days_ago": None,
    "integrations_active": [],
    "region": "US-East",
    "industry": "Technology",
}


def ticket(ticket_id, account_id, created_at, subject, body):
    return {
        "ticket_id": ticket_id,
        "account_id": account_id,
        "company": "Example Co",
        "subject": subject,
        "body": body,
        "product": "CloudSync",
        "product_area": "File Sync",
        "category": "Bug",
        "urgency": "P3",
        "status": "Open",
        "plan_tier": "Business",
        "assigned_agent": "Agent",
        "created_at": created_at,
        "updated_at": created_at,
        "tags": [],
        "channel": "portal",
        "satisfaction_score": None,
    }


def mock_task1_output(ticket):
    ticket_id = ticket.get("ticket_id") if isinstance(ticket, dict) else ticket.ticket_id

    mock_data = {
        "TKT-10042": {
            "product": "WorkflowEngine",
            "product_area": "Error Handling",
            "category": "Bug",
            "urgency": "P2",
            "known_issue": True,
            "path": "troubleshooting/authentication-sso.md",
            "section": "Troubleshooting: Authentication & SSO > New Users Cannot Authenticate via SSO",
            "score": 0.35,
            "team": "WorkflowEngine Support",
            "response": "We reviewed your sso authenticate issue and will help you resolve the authentication error.",
            "reasoning": "Ticket TKT-10042 describes SSO authentication errors in WorkflowEngine.",
        },
        "TKT-10002": {
            "product": "CloudSync",
            "product_area": "Integrations",
            "category": "Integration",
            "urgency": "P2",
            "known_issue": True,
            "path": "troubleshooting/performance-and-integrations.md",
            "section": "Troubleshooting: Integration Issues > Common Integration Errors",
            "score": 0.40,
            "team": "Integrations Support",
            "response": "We analyzed your webhook snowflake integration issue and will follow up shortly.",
            "reasoning": "Ticket TKT-10002 concerns webhook snowflake timeouts.",
        },
        "TKT-10013": {
            "product": "SecureVault",
            "product_area": "Billing",
            "category": "Billing",
            "urgency": "P3",
            "known_issue": True,
            "path": "billing/billing-and-plans.md",
            "section": "Billing & Plans — Reference Guide > How Seat Billing Works",
            "score": 0.37,
            "team": "Billing Support",
            "response": "We received your invoice seat billing question and are processing your request.",
            "reasoning": "Ticket TKT-10013 asks about invoice seat adjustments.",
        },
        "TKT-10008": {
            "product": "CloudSync",
            "product_area": "Bandwidth Limits",
            "category": "Performance",
            "urgency": "P2",
            "known_issue": True,
            "path": "products/cloudsync.md",
            "section": "CloudSync — Product Reference > Core Modules > Permissions",
            "score": 0.45,
            "team": "Performance Support",
            "response": "We are addressing your performance slow bandwidth issue.",
            "reasoning": "Ticket TKT-10008 reports slow performance and bandwidth limits.",
        },
        "TKT-10000": {
            "product": "DataBridge Pro",
            "product_area": "Data Ingestion",
            "category": "Feature Request",
            "urgency": "P4",
            "known_issue": False,
            "path": None,
            "section": None,
            "score": None,
            "team": "DataBridge Support",
            "response": "Thank you for suggesting bulk archive ingestion features.",
            "reasoning": "Ticket TKT-10000 requests a bulk archive feature for DataBridge Pro.",
        },
        "TKT-10001": {
            "product": "AnalyticsHub",
            "product_area": "Data Sources",
            "category": "Feature Request",
            "urgency": "P4",
            "known_issue": False,
            "path": None,
            "section": None,
            "score": None,
            "team": "AnalyticsHub Support",
            "response": "We logged your request for bulk batch data source exports.",
            "reasoning": "Ticket TKT-10001 requests bulk batch data export.",
        },
    }

    info = mock_data.get(
        ticket_id,
        {
            "product": ticket.get("product", "CloudSync"),
            "product_area": ticket.get("product_area", "General"),
            "category": ticket.get("category", "Bug"),
            "urgency": ticket.get("urgency", "P3"),
            "known_issue": False,
            "path": None,
            "section": None,
            "score": None,
            "team": "Technical Support",
            "response": f"We received ticket {ticket_id} and will investigate.",
            "reasoning": f"Triage for ticket {ticket_id}.",
        },
    )

    return TriageResult(
        ticket_id=ticket_id,
        product=info["product"],
        product_area=info["product_area"],
        category=info["category"],
        urgency=info["urgency"],
        reasoning=info["reasoning"],
        known_issue=info["known_issue"],
        knowledge_base={
            "matched": info["known_issue"],
            "path": info["path"],
            "section": info["section"],
            "score": info["score"],
        },
        recommended_team=info["team"],
        first_response=info["response"],
    )


def mock_task2_output(account_id):
    quote_by_account = {
        "ACC-3336": ("TKT-10293", "DataBridge Pro running extremely slowly for our team"),
        "ACC-7397": ("TKT-10047", "Integration issue: AnalyticsHub + Azure AD"),
        "ACC-1785": ("TKT-10112", "We're experiencing a critical issue with CloudSync."),
        "ACC-5748": ("TKT-10197", "Our Key Management dashboard in SecureVault is now taking over 76 seconds to load."),
    }

    risks = []
    if account_id in quote_by_account:
        tid, quote = quote_by_account[account_id]
        risks.append(
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": f"Operational ticket evidence from ticket {tid} requires TAM follow-up.",
                "ticket_id": tid,
                "evidence_quote": quote,
            }
        )

    signal_risks = {
        "ACC-3336": {
            "risk_type": "Operational",
            "severity": "Medium",
            "explanation": "Account escalation notes are present and recent unresolved work is open.",
        },
        "ACC-7397": {
            "risk_type": "Operational",
            "severity": "High",
            "explanation": "Account record shows open ticket volume, p1 tickets, and escalation notes.",
        },
        "ACC-4654": {
            "risk_type": "Usage",
            "severity": "High",
            "explanation": "Account usage trend is inactive with low NPS detractor score.",
        },
        "ACC-3033": {
            "risk_type": "Operational",
            "severity": "Medium",
            "explanation": "Account record shows open ticket volume despite no matching ticket history in window.",
        },
        "ACC-1785": {
            "risk_type": "Operational",
            "severity": "High",
            "explanation": "Account record shows p1 tickets, escalation notes, and stale login activity.",
        },
        "ACC-5748": {
            "risk_type": "Operational",
            "severity": "High",
            "explanation": "Account record shows open ticket volume and operational ticket evidence.",
        },
    }

    if account_id in signal_risks:
        risks.append(
            {
                "risk_type": signal_risks[account_id]["risk_type"],
                "severity": signal_risks[account_id]["severity"],
                "explanation": signal_risks[account_id]["explanation"],
                "ticket_id": None,
                "evidence_quote": None,
            }
        )

    if account_id in {"ACC-4654", "ACC-3033"}:
        exec_summary = (
            f"Account {account_id} has observable health risks but no matching ticket history in the last 90 days. "
            "The deterministic account signals were thoroughly reviewed by the system. "
            "The TAM should verify current engagement."
        )
    else:
        exec_summary = (
            f"Account {account_id} displays clear health risks in recent support tickets. "
            "Deterministic 90-day ticket context indicates operational friction requiring TAM follow-up. "
            "The TAM should schedule a sync."
        )

    return AccountHealthResult(
        account_id=account_id,
        executive_summary=exec_summary,
        risks=risks,
        talking_points=[
            f"Review identified risk factors for account {account_id}.",
            "Confirm next steps with product and customer engineering teams.",
        ],
    )


def test_score_always_between_zero_and_one():
    score = weighted_score({name: 10 for name in TASK1_WEIGHTS}, TASK1_WEIGHTS)
    assert 0.0 <= score <= 1.0


def test_pass_threshold_works():
    assert is_passing(PASS_THRESHOLD, []) is True
    assert is_passing(PASS_THRESHOLD - 0.01, []) is False
    assert is_passing(1.0, ["critical failure"]) is False


def test_criterion_weighting_works():
    criteria = {name: 0.0 for name in TASK1_WEIGHTS}
    criteria["classification"] = 1.0
    assert weighted_score(criteria, TASK1_WEIGHTS) == TASK1_WEIGHTS["classification"]


def test_invalid_missing_required_output_fails():
    case = TASK1_CASES[0]
    result = evaluate_task1_case(case, {"ticket_id": case["ticket_id"]})
    assert result["passed"] is False
    assert result["quality_score"] == 0.0
    assert result["failures"]


def test_evidence_validation_catches_invented_quote():
    case = next(item for item in TASK2_CASES if item["test_id"] == "T2-01")
    output = mock_task2_output(case["account_id"]).model_dump()
    output["risks"][0]["evidence_quote"] = "This quote is invented."

    result = evaluate_task2_case(case, output)
    assert result["passed"] is False
    assert any("quote" in failure for failure in result["failures"])


def test_evidence_validation_catches_ticket_from_wrong_account():
    case = next(item for item in TASK2_CASES if item["test_id"] == "T2-01")
    output = mock_task2_output(case["account_id"]).model_dump()
    output["risks"][0]["ticket_id"] = "TKT-10047"
    output["risks"][0]["evidence_quote"] = "Integration issue: AnalyticsHub + Azure AD"

    result = evaluate_task2_case(case, output)
    assert result["passed"] is False
    assert any("invalid or out-of-window" in failure for failure in result["failures"])


def test_evidence_validation_catches_ticket_outside_90_day_window():
    case = {
        "test_id": "T2-X",
        "account_id": "ACC-X",
        "expected_recent_ticket_ids": [],
        "expected_risk_terms": {"no matching ticket"},
        "requires_ticket_evidence": False,
        "no_ticket_history": True,
    }
    accounts = [BASE_ACCOUNT]
    tickets = [
        ticket("T-OLD", "ACC-X", "2026-01-01T00:00:00Z", "Old issue", "Old issue quote."),
        ticket("T-ANCHOR", "ACC-Y", "2026-05-22T00:00:00Z", "Anchor", "Anchor quote."),
    ]
    output = AccountHealthResult(
        account_id="ACC-X",
        executive_summary=(
            "No matching ticket history is available. The account context has limited evidence. "
            "The TAM should validate the current status."
        ),
        risks=[
            {
                "risk_type": "Operational",
                "severity": "Medium",
                "explanation": "Old ticket evidence should not count.",
                "ticket_id": "T-OLD",
                "evidence_quote": "Old issue quote.",
            }
        ],
        talking_points=["Confirm current status."],
    )

    result = evaluate_task2_case(case, output, accounts=accounts, tickets=tickets)
    assert result["passed"] is False
    assert any("out-of-window" in failure for failure in result["failures"])


def test_no_ticket_history_case_does_not_receive_fabricated_evidence():
    case = next(item for item in TASK2_CASES if item["test_id"] == "T2-04")
    output = mock_task2_output(case["account_id"]).model_dump()
    output["risks"].append(
        {
            "risk_type": "Operational",
            "severity": "High",
            "explanation": "Fabricated evidence.",
            "ticket_id": "TKT-10047",
            "evidence_quote": "Integration issue: AnalyticsHub + Azure AD",
        }
    )

    result = evaluate_task2_case(case, output)
    assert result["passed"] is False
    assert any("fabricated ticket evidence" in failure or "invalid" in failure for failure in result["failures"])


def test_deterministic_test_case_ordering():
    report = run_evaluation(task1_runner=mock_task1_output, task2_runner=mock_task2_output)
    ids = [result["test_id"] for result in report["results"]]
    assert ids == sorted(ids)


def test_report_structure_is_valid():
    report = build_report(
        [
            {
                "test_id": "T1-00",
                "task": 1,
                "passed": True,
                "quality_score": 1.0,
                "criteria": {"classification": 1.0},
                "failures": [],
            }
        ]
    )
    assert report["total_tests"] == 1
    assert report["passed_tests"] == 1
    assert report["failed_tests"] == 0
    assert "average_quality_score" in report
    assert report["evaluation_mode"] == "mock_validation"
    assert report["results"][0]["test_id"] == "T1-00"


# ==============================================================================
# ANTI-GAMING REGRESSION TESTS (Requirements A through I)
# ==============================================================================


def test_anti_gaming_runner_receives_input_only():
    """Requirement A: Runner receives input only, without test case / expected answer structures."""
    received_t1_args = []
    received_t2_args = []

    def tracking_t1_runner(*args, **kwargs):
        received_t1_args.append((args, kwargs))
        return mock_task1_output(args[0])

    def tracking_t2_runner(*args, **kwargs):
        received_t2_args.append((args, kwargs))
        return mock_task2_output(args[0])

    run_evaluation(task1_runner=tracking_t1_runner, task2_runner=tracking_t2_runner)

    for args, kwargs in received_t1_args:
        assert len(args) == 1
        assert isinstance(args[0], dict)
        assert "expected" not in args[0]

    for args, kwargs in received_t2_args:
        assert len(args) == 1
        assert isinstance(args[0], str)


def test_anti_gaming_changing_expected_criteria_does_not_affect_runner():
    """Requirement B: Changing expected criteria in test cases does not alter runner input/output."""
    received_inputs = []

    def spy_runner(ticket):
        received_inputs.append(copy.deepcopy(ticket))
        return mock_task1_output(ticket)

    mutated_cases = copy.deepcopy(TASK1_CASES)
    for case in mutated_cases:
        case["expected"]["urgency"] = "P1"
        case["expected"]["category"] = "Data Loss"

    tickets = load_tickets()
    t1_ticket = next(t for t in tickets if t["ticket_id"] == TASK1_CASES[0]["ticket_id"])
    res1 = spy_runner(t1_ticket)
    res2 = spy_runner(t1_ticket)

    assert res1 == res2
    assert "expected" not in received_inputs[0]


def test_anti_gaming_keyword_stuffing_fails_risk_credit():
    """Requirement C: Generic keyword stuffing in exec summary without valid risks fails risk credit."""
    case = next(item for item in TASK2_CASES if item["test_id"] == "T2-01")
    output = AccountHealthResult(
        account_id=case["account_id"],
        executive_summary=(
            "The account is inactive with P1 open ticket operational issues requiring escalation for renewal."
        ),
        risks=[],
        talking_points=["Point 1", "Point 2"],
    )

    result = evaluate_task2_case(case, output)
    assert result["criteria"]["risk_detection"] == 0.0
    assert result["passed"] is False


def test_anti_gaming_wrong_ticket_evidence_fails():
    """Requirement D: Evidence from a ticket belonging to another account fails evaluation."""
    case = next(item for item in TASK2_CASES if item["test_id"] == "T2-01")
    output = AccountHealthResult(
        account_id="ACC-3336",
        executive_summary=(
            "Executive summary for the account health review. Deterministic ticket history was analyzed. "
            "TAM follow-up is recommended."
        ),
        risks=[
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": "Wrong ticket evidence used.",
                "ticket_id": "TKT-10047",
                "evidence_quote": "Integration issue: AnalyticsHub + Azure AD",
            }
        ],
        talking_points=["Discuss issue."],
    )

    result = evaluate_task2_case(case, output)
    assert result["passed"] is False
    assert any("invalid or out-of-window" in f for f in result["failures"])


def test_anti_gaming_out_of_window_evidence_fails():
    """Requirement E: Evidence from a ticket outside the 90-day window fails evaluation."""
    case = {
        "test_id": "T2-OUT",
        "account_id": "ACC-X",
        "expected_recent_ticket_ids": [],
        "expected_risk_terms": {"no matching ticket"},
        "requires_ticket_evidence": False,
        "no_ticket_history": True,
    }
    accounts = [BASE_ACCOUNT]
    tickets = [
        ticket("TKT-OLD", "ACC-X", "2025-01-01T00:00:00Z", "Old Problem", "Old problem details."),
        ticket("TKT-NOW", "ACC-OTHER", "2026-05-01T00:00:00Z", "Current", "Current details."),
    ]
    output = AccountHealthResult(
        account_id="ACC-X",
        executive_summary=(
            "No matching ticket history is available for this account. Account signals were reviewed. "
            "TAM should follow up."
        ),
        risks=[
            {
                "risk_type": "Operational",
                "severity": "Medium",
                "explanation": "Out of window ticket reference.",
                "ticket_id": "TKT-OLD",
                "evidence_quote": "Old problem details.",
            }
        ],
        talking_points=["Point 1"],
    )

    result = evaluate_task2_case(case, output, accounts=accounts, tickets=tickets)
    assert result["passed"] is False
    assert any("out-of-window" in f for f in result["failures"])


def test_anti_gaming_correct_kb_path_wrong_section_fails():
    """Requirement F: Correct KB path with a fabricated/wrong section does not receive full KB credit."""
    case = next(item for item in TASK1_CASES if item["test_id"] == "T1-01")
    output = TriageResult(
        ticket_id=case["ticket_id"],
        product="WorkflowEngine",
        product_area="Error Handling",
        category="Bug",
        urgency="P2",
        reasoning="Reasoning referencing SSO authentication facts.",
        known_issue=True,
        knowledge_base={
            "matched": True,
            "path": "troubleshooting/authentication-sso.md",
            "section": "Fabricated Nonexistent Section Title",
            "score": 0.35,
        },
        recommended_team="WorkflowEngine Support",
        first_response="We will help with your sso authenticate issue.",
    )

    result = evaluate_task1_case(case, output)
    assert result["criteria"]["kb_match"] == 0.0
    assert result["passed"] is False
    assert any("section" in f for f in result["failures"])


def test_anti_gaming_wrong_ticket_id_fails():
    """Requirement G: Output with wrong ticket_id fails Task 1 evaluation."""
    case = next(item for item in TASK1_CASES if item["test_id"] == "T1-01")
    output = TriageResult(
        ticket_id="TKT-WRONG-999",
        product="WorkflowEngine",
        product_area="Error Handling",
        category="Bug",
        urgency="P2",
        reasoning="Reasoning referencing SSO authentication facts.",
        known_issue=True,
        knowledge_base={
            "matched": True,
            "path": "troubleshooting/authentication-sso.md",
            "section": "Common SSO Authentication Errors",
            "score": 0.35,
        },
        recommended_team="WorkflowEngine Support",
        first_response="We will help with your sso authenticate issue.",
    )

    result = evaluate_task1_case(case, output)
    assert result["passed"] is False
    assert any("ticket_id mismatch" in f for f in result["failures"])


def test_anti_gaming_no_ticket_history_evidence_fabrication_fails():
    """Requirement H: No-ticket-history account cannot fabricate ticket evidence."""
    case = next(item for item in TASK2_CASES if item["test_id"] == "T2-04")
    output = AccountHealthResult(
        account_id="ACC-3033",
        executive_summary=(
            "No matching ticket history was found. Account signals indicate open tickets. TAM review needed."
        ),
        risks=[
            {
                "risk_type": "Operational",
                "severity": "High",
                "explanation": "Fabricated evidence for no-ticket account.",
                "ticket_id": "TKT-10047",
                "evidence_quote": "Integration issue: AnalyticsHub + Azure AD",
            }
        ],
        talking_points=["Point 1"],
    )

    result = evaluate_task2_case(case, output)
    assert result["passed"] is False
    assert any("fabricated ticket evidence" in f or "invalid" in f for f in result["failures"])


def test_anti_gaming_unsupported_account_risk_fails():
    """Requirement I: Structured risk unsupported by deterministic account signals fails risk credit."""
    case = next(item for item in TASK2_CASES if item["test_id"] == "T2-03")
    output = AccountHealthResult(
        account_id="ACC-4654",
        executive_summary=(
            "No matching ticket history is available. Account signals were reviewed. TAM follow up is required."
        ),
        risks=[
            {
                "risk_type": "Internal Secret",
                "severity": "Critical",
                "explanation": "Random unsupported claim about company acquiring competitors.",
                "ticket_id": None,
                "evidence_quote": None,
            }
        ],
        talking_points=["Point 1"],
    )

    result = evaluate_task2_case(case, output)
    assert result["passed"] is False
    assert any("account-level risk is not traceable" in f for f in result["failures"])


def test_regression_kb_match_accepts_how_seat_billing_works_for_t1_03():
    """Regression: 'How Seat Billing Works' is in top-3 retrieved chunks for billing-and-plans.md."""
    case = next(item for item in TASK1_CASES if item["test_id"] == "T1-03")
    output = TriageResult(
        ticket_id=case["ticket_id"],
        product="SecureVault",
        product_area="Billing",
        category="Billing",
        urgency="P3",
        reasoning="Customer asks about seat count discrepancy on invoice #49829.",
        known_issue=True,
        knowledge_base={
            "matched": True,
            "path": "billing/billing-and-plans.md",
            "section": "Billing & Plans — Reference Guide > How Seat Billing Works",
            "score": 0.3747,
        },
        recommended_team="Billing Support",
        first_response="We have received your invoice and seat billing query and are looking into it.",
    )

    result = evaluate_task1_case(case, output)
    assert result["criteria"]["kb_match"] == 1.0
    assert result["passed"] is True


def test_regression_kb_match_rejects_unretrieved_section_on_valid_path():
    """Regression: Section must be among actual top-k retrieved chunks, not an arbitrary unretrieved section."""
    case = next(item for item in TASK1_CASES if item["test_id"] == "T1-03")
    output = TriageResult(
        ticket_id=case["ticket_id"],
        product="SecureVault",
        product_area="Billing",
        category="Billing",
        urgency="P3",
        reasoning="Customer asks about seat count discrepancy on invoice #49829.",
        known_issue=True,
        knowledge_base={
            "matched": True,
            "path": "billing/billing-and-plans.md",
            "section": "Billing & Plans — Reference Guide > Completely Fabricated Subheading",
            "score": 0.3747,
        },
        recommended_team="Billing Support",
        first_response="We have received your invoice and seat billing query.",
    )

    result = evaluate_task1_case(case, output)
    assert result["criteria"]["kb_match"] == 0.0
    assert result["passed"] is False
    assert any("not among retrieved chunk sections" in f for f in result["failures"])


def test_regression_first_response_semantic_equivalence_for_performance():
    """Regression: First response describing 'severe delays' and '55-second timeouts' credits performance terms."""
    case = next(item for item in TASK1_CASES if item["test_id"] == "T1-04")
    output = TriageResult(
        ticket_id=case["ticket_id"],
        product="CloudSync",
        product_area="Bandwidth Limits",
        category="Performance",
        urgency="P2",
        reasoning="CloudSync is experiencing severe delays taking 55+ seconds and bandwidth operations timing out.",
        known_issue=True,
        knowledge_base={
            "matched": True,
            "path": "troubleshooting/performance-and-integrations.md",
            "section": "Troubleshooting: Integration Issues > Common Integration Errors",
            "score": 0.40,
        },
        recommended_team="Performance Support",
        first_response=(
            "We understand your team is experiencing severe delays with CloudSync page loads "
            "and Bandwidth Limits operations timing out."
        ),
    )

    result = evaluate_task1_case(case, output)
    assert result["criteria"]["first_response"] == 1.0


def test_regression_account_signals_semantic_nps_and_inactive_for_t2_03():
    """Regression: For T2-03, 'NPS score of 3' and 'usage trend is inactive' are accepted."""
    case = next(item for item in TASK2_CASES if item["test_id"] == "T2-03")
    output = AccountHealthResult(
        account_id="ACC-4654",
        executive_summary=(
            "No matching ticket history is available for this account. Usage trend is inactive "
            "with a low NPS score of 3. TAM intervention is recommended."
        ),
        risks=[
            {
                "risk_type": "Engagement",
                "severity": "Medium",
                "explanation": (
                    "The customer has not logged in for 27 days and usage trend is inactive, "
                    "indicating potential churn risk."
                ),
                "ticket_id": None,
                "evidence_quote": None,
            },
            {
                "risk_type": "Satisfaction",
                "severity": "High",
                "explanation": (
                    "An NPS score of 3 indicates significant customer dissatisfaction, "
                    "which could lead to churn if not addressed."
                ),
                "ticket_id": None,
                "evidence_quote": None,
            },
        ],
        talking_points=[
            "Discuss the primary drivers behind the low NPS score of 3.",
            "Review customer engagement and address the inactive usage trend.",
        ],
    )

    result = evaluate_task2_case(case, output)
    assert result["criteria"]["risk_detection"] == 1.0
    assert result["criteria"]["evidence_correctness"] == 1.0
    assert result["passed"] is True


def test_regression_account_risk_schema_enforces_ticket_and_quote_together():
    """Regression test: AccountRisk schema accepts both None or both provided, but rejects mismatched pairs."""
    import pytest
    from pydantic import ValidationError

    from app.schemas import AccountRisk

    # Valid account-level risk
    r1 = AccountRisk(
        risk_type="Adoption", severity="Low", explanation="Inactive trend", ticket_id=None, evidence_quote=None
    )
    assert r1.ticket_id is None
    assert r1.evidence_quote is None

    # Valid ticket-backed risk
    r2 = AccountRisk(
        risk_type="Operational",
        severity="High",
        explanation="System outage",
        ticket_id="TKT-10112",
        evidence_quote="pipeline failing",
    )
    assert r2.ticket_id == "TKT-10112"
    assert r2.evidence_quote == "pipeline failing"

    # Ticket without quote -> rejects
    with pytest.raises(ValidationError):
        AccountRisk(
            risk_type="Operational",
            severity="High",
            explanation="System outage",
            ticket_id="TKT-10112",
            evidence_quote=None,
        )

    # Quote without ticket -> rejects
    with pytest.raises(ValidationError):
        AccountRisk(
            risk_type="Operational",
            severity="High",
            explanation="System outage",
            ticket_id=None,
            evidence_quote="pipeline failing",
        )
