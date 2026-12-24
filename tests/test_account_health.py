import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.account_health import (
    build_account_health_prompt,
    calculate_account_signals,
    count_sentences,
    extract_ticket_evidence,
    get_recent_account_tickets,
    get_reference_date,
    summarize_account_health,
    validate_executive_summary,
)
from app.data import get_account, load_accounts, load_tickets
from app.schemas import AccountHealthLLMResult, AccountRisk

BASE_ACCOUNT = {
    "account_id": "ACC-X",
    "company": "Example Co",
    "tam": "Taylor",
    "plan_tier": "Business",
    "arr_usd": 120000,
    "seats_licensed": 100,
    "seats_active": 80,
    "products": ["CloudSync"],
    "health_status": "Healthy",
    "usage_trend": "Stable",
    "open_tickets": 0,
    "p1_tickets_last_30d": 0,
    "customer_since": "2025-01-01",
    "renewal_date": "2026-08-01",
    "last_qbr_date": "2026-01-01",
    "primary_contact": {"name": "Alex", "title": "VP"},
    "escalation_notes": [],
    "nps_score": None,
    "last_login_days_ago": None,
    "integrations_active": [],
    "region": "US-East",
    "industry": "Technology",
}


def ticket(ticket_id, account_id, created_at, body, **overrides):
    record = {
        "ticket_id": ticket_id,
        "account_id": account_id,
        "company": "Example Co",
        "subject": "Critical sync issue",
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
    record.update(overrides)
    return record


def valid_llm_result(**overrides):
    result = {
        "executive_summary": (
            "The account has measurable risk signals. Recent support context should be reviewed "
            "before the next customer conversation. The TAM should confirm ownership and next steps."
        ),
        "risks": [],
        "talking_points": ["Confirm current business priorities.", "Review open support concerns."],
    }
    result.update(overrides)
    return result


def test_known_account_lookup():
    account = get_account("ACC-3336")

    assert account is not None
    assert account["company"] == "Omni Consumer Products"


def test_exact_account_id_ticket_matching_only():
    recent = get_recent_account_tickets("ACC-7397")

    assert [ticket["ticket_id"] for ticket in recent] == ["TKT-10047"]
    assert recent[0]["company"] == "Bluth Company"


def test_missing_account_handling():
    with pytest.raises(ValueError, match="Account not found"):
        summarize_account_health("ACC-DOES-NOT-EXIST", llm_call=lambda _prompt: valid_llm_result())


def test_no_matching_tickets_handling():
    captured_prompt = {}

    def fake_llm(prompt):
        captured_prompt["text"] = prompt
        return valid_llm_result(
            executive_summary=(
                "Polaris Group is marked healthy with increasing usage. No matching ticket history is available "
                "for this account ID. The TAM should still review open-ticket counters and login recency "
                "with the customer."
            ),
            talking_points=["Confirm whether account-level open ticket counts need follow-up."],
        )

    result = summarize_account_health("ACC-3033", llm_call=fake_llm)

    assert result.account_id == "ACC-3033"
    assert result.risks == []
    assert "No matching ticket history is available" in captured_prompt["text"]


def test_correct_90_day_filtering():
    tickets = [
        ticket("T-NEW", "ACC-X", "2026-05-22T00:00:00Z", "This is failing for users."),
        ticket("T-OLD", "ACC-X", "2026-01-01T00:00:00Z", "This old issue should not count."),
        ticket("T-ANCHOR", "ACC-Y", "2026-05-22T01:00:00Z", "Anchor ticket."),
    ]
    reference = get_reference_date(tickets)

    recent = get_recent_account_tickets("ACC-X", tickets, reference_date=reference)

    assert reference == datetime(2026, 5, 22, 1, 0, tzinfo=timezone.utc)
    assert [item["ticket_id"] for item in recent] == ["T-NEW"]


def test_risk_signal_calculation():
    account = {
        **BASE_ACCOUNT,
        "health_status": "At Risk",
        "usage_trend": "Inactive",
        "open_tickets": 7,
        "p1_tickets_last_30d": 2,
        "nps_score": 4,
        "last_login_days_ago": 45,
        "escalation_notes": ["Decision maker considering competing vendor evaluation"],
    }
    recent = [ticket("T-1", "ACC-X", "2026-05-22T00:00:00Z", "URGENT - users are blocked.", urgency="P1")]

    signals = calculate_account_signals(account, recent, datetime(2026, 5, 22, tzinfo=timezone.utc))

    assert signals["recent_ticket_count"] == 1
    assert signals["recent_unresolved_ticket_count"] == 1
    assert signals["recent_p1_ticket_count"] == 1
    assert any("At Risk" in flag for flag in signals["flags"])
    assert any("stale" in flag for flag in signals["flags"])


def test_exact_evidence_quote_extraction():
    source = ticket(
        "T-1",
        "ACC-X",
        "2026-05-22T00:00:00Z",
        "Everything is fine. URGENT - users are blocked from syncing files. Please help.",
    )

    evidence = extract_ticket_evidence([source])

    assert any(item["quote"] == "URGENT - users are blocked from syncing files." for item in evidence)


def test_missing_null_account_fields_are_represented_in_prompt():
    account = {**BASE_ACCOUNT, "nps_score": None, "last_login_days_ago": None}
    signals = calculate_account_signals(account, [], datetime(2026, 5, 22, tzinfo=timezone.utc))
    prompt = build_account_health_prompt(account, signals, [], [])

    parsed_signals = json.loads(
        prompt.split("Deterministic account signals:\n", 1)[1].split("\n\nRecent tickets", 1)[0]
    )
    assert parsed_signals["nps_score"] is None
    assert parsed_signals["last_login_days_ago"] is None


def test_executive_summary_sentence_validation():
    validate_executive_summary("One. Two. Three.")
    assert count_sentences("One. Two. Three.") == 3

    with pytest.raises(ValueError):
        validate_executive_summary("Only one sentence.")


def test_structured_output_validation():
    risk = AccountRisk(
        risk_type="Operational",
        severity="High",
        explanation="Recent P1 issue.",
        ticket_id="T-1",
        evidence_quote="URGENT - users are blocked.",
    )
    result = AccountHealthLLMResult.model_validate(valid_llm_result(risks=[risk.model_dump()]))

    assert result.risks[0].severity == "High"
    with pytest.raises(ValidationError):
        AccountRisk(risk_type="Operational", severity="Severe", explanation="Bad enum")


def test_deterministic_ordering():
    tickets = [
        ticket("T-2", "ACC-X", "2026-05-20T00:00:00Z", "Second ticket."),
        ticket("T-1", "ACC-X", "2026-05-21T00:00:00Z", "First ticket."),
    ]
    reference = datetime(2026, 5, 22, tzinfo=timezone.utc)

    assert [item["ticket_id"] for item in get_recent_account_tickets("ACC-X", tickets, reference)] == ["T-1", "T-2"]


def test_same_input_produces_same_preprocessing_and_evidence():
    accounts = load_accounts()
    tickets = load_tickets()
    account = get_account("ACC-3336", accounts)
    reference = get_reference_date(tickets)

    first_recent = get_recent_account_tickets("ACC-3336", tickets, reference)
    second_recent = get_recent_account_tickets("ACC-3336", tickets, reference)

    assert calculate_account_signals(account, first_recent, reference) == calculate_account_signals(
        account, second_recent, reference
    )
    assert extract_ticket_evidence(first_recent) == extract_ticket_evidence(second_recent)


def test_mocked_end_to_end_account_health():
    def fake_llm(prompt):
        return valid_llm_result(
            executive_summary=(
                "Omni Consumer Products shows account-level risk signals. The record indicates At Risk health "
                "and inactive usage. A recent matching ticket reports DataBridge Pro performance degradation. "
                "The TAM should align support follow-up before renewal discussions."
            ),
            risks=[
                {
                    "risk_type": "Operational",
                    "severity": "High",
                    "explanation": "Recent matching ticket describes performance degradation.",
                    "ticket_id": "TKT-10293",
                    "evidence_quote": (
                        "We've noticed significant performance degradation in DataBridge Pro over the past 12 days."
                    ),
                }
            ],
            talking_points=[
                "Confirm whether DataBridge Pro performance is still affecting users.",
                "Review renewal readiness and escalation ownership.",
            ],
        )

    result = summarize_account_health("ACC-3336", llm_call=fake_llm)

    assert result.account_id == "ACC-3336"
    assert result.risks[0].ticket_id == "TKT-10293"
    assert "performance degradation" in result.risks[0].evidence_quote
    assert len(result.talking_points) == 2


def test_adversarial_incomplete_data_and_invalid_quote_rejected():
    account = {**BASE_ACCOUNT, "account_id": "ACC-X", "nps_score": None, "last_login_days_ago": None}
    tickets = [ticket("T-1", "ACC-X", "2026-05-22T00:00:00Z", "Actual source quote.")]

    def fake_llm(_prompt):
        return valid_llm_result(
            risks=[
                {
                    "risk_type": "Operational",
                    "severity": "Medium",
                    "explanation": "Invented quote should be rejected.",
                    "ticket_id": "T-1",
                    "evidence_quote": "This quote is not in the ticket.",
                }
            ]
        )

    with pytest.raises(ValueError, match="evidence_quote"):
        summarize_account_health("ACC-X", llm_call=fake_llm, accounts=[account], tickets=tickets)
