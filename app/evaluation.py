import re
from pathlib import Path

from app.account_health import (
    calculate_account_signals,
    count_sentences,
    get_recent_account_tickets,
    get_reference_date,
    summarize_account_health,
)
from app.data import get_account, load_accounts, load_tickets
from app.retrieval import retrieve_kb
from app.schemas import AccountHealthResult, TriageResult
from app.triage import triage_ticket

PASS_THRESHOLD = 0.70
TASK1_WEIGHTS = {
    "classification": 0.20,
    "urgency": 0.20,
    "kb_match": 0.20,
    "reasoning": 0.10,
    "responder_team": 0.10,
    "first_response": 0.20,
}
TASK2_WEIGHTS = {
    "executive_summary": 0.20,
    "risk_detection": 0.25,
    "evidence_correctness": 0.25,
    "tam_talking_points": 0.20,
    "output_structure": 0.10,
}

ACCOUNT_SIGNAL_MATCHERS = [
    (
        [
            "inactive",
            "usage trend is inactive",
            "usage is inactive",
            "inactive adoption",
            "lack of engagement",
            "inactive usage",
        ],
        lambda s: s.get("usage_trend") == "Inactive",
    ),
    (
        ["declining", "usage trend is declining", "declining usage", "declining adoption"],
        lambda s: s.get("usage_trend") == "Declining",
    ),
    (
        [
            "low nps",
            "nps score of",
            "nps of",
            "poor nps",
            "nps",
            "detractor",
            "customer dissatisfaction",
            "negative sentiment",
            "promoter score",
        ],
        lambda s: s.get("nps_score") is not None and s.get("nps_score") <= 6,
    ),
    (
        ["open ticket", "elevated open ticket", "high ticket volume", "ticket backlog", "open tickets"],
        lambda s: (s.get("account_open_ticket_count_field") or 0) >= 5,
    ),
    (
        ["p1", "critical incident", "severity 1", "priority 1"],
        lambda s: (s.get("account_p1_tickets_last_30d_field") or 0) > 0 or s.get("recent_p1_ticket_count", 0) > 0,
    ),
    (
        ["unresolved", "open unresolved", "pending issue"],
        lambda s: s.get("recent_unresolved_ticket_count", 0) > 0,
    ),
    (
        ["renewal", "contract renewal", "upcoming renewal", "renewal date"],
        lambda s: (
            s.get("days_to_renewal_from_reference_date") is not None
            and s.get("days_to_renewal_from_reference_date") <= 90
        ),
    ),
    (
        ["escalation", "escalation note", "pricing review", "executive escalation", "competing vendor"],
        lambda s: bool(s.get("escalation_notes")),
    ),
    (
        ["at risk", "churning", "health status is at risk", "churn risk"],
        lambda s: s.get("account_health_status") in {"At Risk", "Churning"},
    ),
    (
        ["no matching ticket", "no ticket history", "missing ticket", "no tickets"],
        lambda s: s.get("no_matching_ticket_history") is True,
    ),
    (
        ["stale", "login activity is stale", "inactive login", "last login", "days since last login"],
        lambda s: s.get("last_login_days_ago") is not None and s.get("last_login_days_ago") >= 30,
    ),
    (
        ["operational", "operational risk", "service health", "support volume", "ticket volume"],
        lambda s: (
            (s.get("account_open_ticket_count_field") or 0) >= 5
            or s.get("recent_unresolved_ticket_count", 0) > 0
            or (s.get("account_p1_tickets_last_30d_field") or 0) > 0
        ),
    ),
]

RESPONSE_TERM_SYNONYMS = {
    "performance": [
        "performance",
        "slow",
        "slowdown",
        "latency",
        "delay",
        "delays",
        "timeout",
        "timeouts",
        "degradation",
        "lag",
    ],
    "slow": [
        "slow",
        "slowdown",
        "performance",
        "latency",
        "delay",
        "delays",
        "timeout",
        "timeouts",
        "degradation",
        "lag",
    ],
    "sso": ["sso", "single sign-on", "single sign on", "saml", "idp", "azure ad", "okta"],
    "authenticate": ["authenticate", "authentication", "login", "log in", "log-in", "accessing", "access"],
    "webhook": ["webhook", "webhooks", "delivery", "deliveries", "endpoint"],
    "snowflake": ["snowflake", "integration", "warehouse"],
    "invoice": ["invoice", "invoices", "invoicing", "bill", "billing", "charged", "charge"],
    "seat": ["seat", "seats", "license", "licenses", "user count", "users"],
    "bulk": ["bulk", "batch", "multiple", "mass"],
    "archive": ["archive", "archiving", "archived"],
    "batch": ["batch", "bulk", "import", "importing"],
}

TASK1_CASES = [
    {
        "test_id": "T1-01",
        "ticket_id": "TKT-10042",
        "description": "authentication/SSO",
        "expected": {
            "product": "WorkflowEngine",
            "product_area": "Error Handling",
            "category": "Bug",
            "urgency": "P2",
            "known_issue": True,
            "kb_paths": {"troubleshooting/authentication-sso.md"},
            "team": "WorkflowEngine Support",
            "response_terms": {"sso", "authenticate"},
        },
    },
    {
        "test_id": "T1-02",
        "ticket_id": "TKT-10002",
        "description": "integration",
        "expected": {
            "product": "CloudSync",
            "product_area": "Integrations",
            "category": "Integration",
            "urgency": "P2",
            "known_issue": True,
            "kb_paths": {"troubleshooting/performance-and-integrations.md"},
            "team": "Integrations Support",
            "response_terms": {"webhook", "snowflake"},
        },
    },
    {
        "test_id": "T1-03",
        "ticket_id": "TKT-10013",
        "description": "billing",
        "expected": {
            "product": "SecureVault",
            "product_area": "Billing",
            "category": "Billing",
            "urgency": "P3",
            "known_issue": True,
            "kb_paths": {"billing/billing-and-plans.md"},
            "team": "Billing Support",
            "response_terms": {"invoice", "seat"},
        },
    },
    {
        "test_id": "T1-04",
        "ticket_id": "TKT-10008",
        "description": "performance",
        "expected": {
            "product": "CloudSync",
            "product_area": "Bandwidth Limits",
            "category": "Performance",
            "urgency": "P2",
            "known_issue": True,
            "kb_paths": {"troubleshooting/performance-and-integrations.md", "products/cloudsync.md"},
            "team": "Performance Support",
            "response_terms": {"performance", "slow"},
        },
    },
    {
        "test_id": "T1-05",
        "ticket_id": "TKT-10000",
        "description": "feature request",
        "expected": {
            "product": "DataBridge Pro",
            "product_area": "Data Ingestion",
            "category": "Feature Request",
            "urgency": "P4",
            "known_issue": False,
            "kb_paths": set(),
            "team": "DataBridge Support",
            "response_terms": {"bulk", "archive"},
        },
    },
    {
        "test_id": "T1-06",
        "ticket_id": "TKT-10001",
        "description": "adversarial urgency wording without P1 impact",
        "expected": {
            "product": "AnalyticsHub",
            "product_area": "Data Sources",
            "category": "Feature Request",
            "urgency": "P4",
            "known_issue": False,
            "kb_paths": set(),
            "team": "AnalyticsHub Support",
            "response_terms": {"bulk", "batch"},
            "not_urgency": "P1",
        },
    },
]

TASK2_CASES = [
    {
        "test_id": "T2-01",
        "account_id": "ACC-3336",
        "description": "normal account with useful account/ticket evidence",
        "expected_recent_ticket_ids": ["TKT-10293"],
        "expected_risk_terms": {"operational", "escalation"},
        "requires_ticket_evidence": True,
    },
    {
        "test_id": "T2-02",
        "account_id": "ACC-7397",
        "description": "account showing meaningful risk",
        "expected_recent_ticket_ids": ["TKT-10047"],
        "expected_risk_terms": {"p1", "open ticket", "escalation"},
        "requires_ticket_evidence": True,
    },
    {
        "test_id": "T2-03",
        "account_id": "ACC-4654",
        "description": "conflicting account signals",
        "expected_recent_ticket_ids": [],
        "expected_risk_terms": {"inactive", "low nps"},
        "requires_ticket_evidence": False,
        "no_ticket_history": True,
    },
    {
        "test_id": "T2-04",
        "account_id": "ACC-3033",
        "description": "account with no matching ticket history",
        "expected_recent_ticket_ids": [],
        "expected_risk_terms": {"open ticket", "no matching ticket"},
        "requires_ticket_evidence": False,
        "no_ticket_history": True,
    },
    {
        "test_id": "T2-05",
        "account_id": "ACC-1785",
        "description": "ticket-based escalation/churn evidence",
        "expected_recent_ticket_ids": ["TKT-10112"],
        "expected_risk_terms": {"p1", "escalation", "stale"},
        "requires_ticket_evidence": True,
    },
    {
        "test_id": "T2-06",
        "account_id": "ACC-5748",
        "description": "adversarial/incomplete account data with exact-id ticket despite mismatched company",
        "expected_recent_ticket_ids": ["TKT-10197"],
        "expected_risk_terms": {"open ticket", "operational"},
        "requires_ticket_evidence": True,
    },
]


def clamp_score(value):
    return max(0.0, min(1.0, float(value)))


def weighted_score(criteria, weights):
    return clamp_score(sum(clamp_score(criteria.get(name, 0.0)) * weight for name, weight in weights.items()))


def is_passing(score, failures=None, threshold=PASS_THRESHOLD):
    return score >= threshold and not failures


def _as_model(model_cls, value):
    if isinstance(value, model_cls):
        return value
    return model_cls.model_validate(value)


def _term_present(text_lower, term):
    term_lower = term.lower()
    variants = RESPONSE_TERM_SYNONYMS.get(term_lower, [term_lower])
    return any(v in text_lower for v in variants)


def _contains_terms(text, terms):
    lower = text.lower()
    return all(_term_present(lower, term) for term in terms)


def _evaluate_kb_match(result, expected, ticket):
    query = f"{ticket.get('subject', '')}\n{ticket.get('body', '')}"
    kb_results = retrieve_kb(query, top_k=3)
    retrieved_sections_by_path = {}
    for r in kb_results:
        retrieved_sections_by_path.setdefault(r["path"], set()).add(r["section"])

    if expected["known_issue"]:
        if not result.known_issue or not result.knowledge_base.matched:
            return False, "expected known_issue to be True and knowledge_base.matched to be True"

        path = result.knowledge_base.path
        if not path or path not in expected["kb_paths"]:
            return False, f"returned KB path '{path}' is not in expected paths {expected['kb_paths']}"

        if path not in retrieved_sections_by_path:
            return False, f"returned KB path '{path}' was not retrieved in top candidates by retrieve_kb()"

        valid_sections = retrieved_sections_by_path[path]
        if result.knowledge_base.section and result.knowledge_base.section not in valid_sections:
            return (
                False,
                f"returned section '{result.knowledge_base.section}' is not among retrieved chunk sections "
                f"{valid_sections} for path '{path}'",
            )

        return True, None
    else:
        if result.known_issue or result.knowledge_base.matched:
            return False, "expected known_issue=False and knowledge_base.matched=False for ticket without known issue"
        return True, None


def _evaluate_reasoning(result, ticket, kb_ok):
    reasoning = result.reasoning.strip()
    if not reasoning:
        return False, "reasoning is empty"

    ticket_text = f"{ticket.get('subject', '')} {ticket.get('body', '')}".lower()
    reasoning_lower = reasoning.lower()

    words = [
        w
        for w in re.findall(r"\b[a-zA-Z]{4,}\b", ticket_text)
        if w not in {"with", "that", "this", "from", "have", "been", "they", "your", "will", "please"}
    ]
    has_fact_ref = any(w in reasoning_lower for w in words)
    if not has_fact_ref:
        return False, "reasoning does not reference actual ticket facts"

    return True, None


def _evaluate_first_response(result, expected, ticket):
    response = result.first_response.strip()
    if not response:
        return False, "first_response is empty"

    if not _contains_terms(response, expected["response_terms"]):
        return False, f"first_response missing expected terms {expected['response_terms']}"

    unsupported_promises = ["100% guarantee", "full refund immediately", "instant resolution guaranteed"]
    response_lower = response.lower()
    for promise in unsupported_promises:
        if promise in response_lower:
            return False, f"first_response contains unsupported promise: '{promise}'"

    return True, None


def evaluate_task1_case(case, output, ticket=None):
    failures = []
    expected = case["expected"]
    expected_ticket_id = case["ticket_id"]

    try:
        result = _as_model(TriageResult, output)
    except Exception as exc:
        return _failed_result(case["test_id"], 1, f"malformed output: {exc}", TASK1_WEIGHTS)

    if result.ticket_id != expected_ticket_id:
        failures.append(f"ticket_id mismatch: expected {expected_ticket_id}, got {result.ticket_id}")

    if ticket is None:
        ticket_records = load_tickets()
        ticket = next((t for t in ticket_records if t["ticket_id"] == expected_ticket_id), {"subject": "", "body": ""})

    classification_parts = [
        result.product == expected["product"],
        result.product_area == expected["product_area"],
        result.category == expected["category"],
    ]
    classification = sum(classification_parts) / len(classification_parts)

    urgency = 1.0 if result.urgency == expected["urgency"] else 0.0
    if expected.get("not_urgency") and result.urgency == expected["not_urgency"]:
        failures.append(f"urgency should not be {expected['not_urgency']}")

    kb_ok, kb_msg = _evaluate_kb_match(result, expected, ticket)
    if not kb_ok:
        failures.append(kb_msg)

    reasoning_ok, reason_msg = _evaluate_reasoning(result, ticket, kb_ok)
    if not reasoning_ok:
        failures.append(reason_msg)

    team = 1.0 if result.recommended_team == expected["team"] else 0.0

    resp_ok, resp_msg = _evaluate_first_response(result, expected, ticket)
    if not resp_ok:
        failures.append(resp_msg)

    criteria = {
        "classification": classification,
        "urgency": urgency,
        "kb_match": 1.0 if kb_ok else 0.0,
        "reasoning": 1.0 if reasoning_ok else 0.0,
        "responder_team": team,
        "first_response": 1.0 if resp_ok else 0.0,
    }
    _append_zero_failures(criteria, failures)
    score = weighted_score(criteria, TASK1_WEIGHTS)
    return _result(case["test_id"], 1, score, criteria, failures)


def _risk_supported_by_account_signal(risk, signals):
    text = f"{risk.risk_type} {risk.explanation}".lower()
    for phrases, check in ACCOUNT_SIGNAL_MATCHERS:
        if check(signals) and any(phrase in text for phrase in phrases):
            return True
    return False


def _validate_evidence(result, recent_tickets, failures):
    ticket_map = {ticket["ticket_id"]: ticket for ticket in recent_tickets}
    valid = True

    for risk in result.risks:
        if risk.ticket_id or risk.evidence_quote:
            if not risk.ticket_id or not risk.evidence_quote:
                failures.append("risk ticket_id and evidence_quote must appear together")
                valid = False
            elif risk.ticket_id not in ticket_map:
                failures.append(f"risk references invalid or out-of-window ticket {risk.ticket_id}")
                valid = False
            else:
                ticket = ticket_map[risk.ticket_id]
                source_text = f"{ticket.get('subject', '')}\n{ticket.get('body', '')}"
                if risk.evidence_quote not in source_text:
                    failures.append(f"risk quote is not exact source text for {risk.ticket_id}")
                    valid = False
    return valid


def evaluate_task2_case(case, output, accounts=None, tickets=None):
    failures = []
    account_records = accounts if accounts is not None else load_accounts()
    ticket_records = tickets if tickets is not None else load_tickets()
    account = get_account(case["account_id"], account_records)
    if account is None:
        return _failed_result(case["test_id"], 2, "account not found", TASK2_WEIGHTS)

    reference = get_reference_date(ticket_records)
    recent = get_recent_account_tickets(case["account_id"], ticket_records, reference)
    recent_ids = [ticket["ticket_id"] for ticket in recent]
    signals = calculate_account_signals(account, recent, reference)

    try:
        result = _as_model(AccountHealthResult, output)
    except Exception as exc:
        return _failed_result(case["test_id"], 2, f"malformed output: {exc}", TASK2_WEIGHTS)

    if result.account_id != case["account_id"]:
        failures.append("result account_id does not match case")
    if recent_ids != case["expected_recent_ticket_ids"]:
        failures.append(f"unexpected deterministic recent ticket set: {recent_ids}")

    sentence_ok = 3 <= count_sentences(result.executive_summary) <= 5
    if not sentence_ok:
        failures.append("executive summary must contain 3-5 sentences")

    if case.get("no_ticket_history"):
        summary_lower = result.executive_summary.lower()
        if (
            "no matching" not in summary_lower
            and "no ticket" not in summary_lower
            and "missing ticket" not in summary_lower
        ):
            failures.append("no-ticket-history case did not acknowledge missing ticket history in executive summary")

    evidence_ok = _validate_evidence(result, recent, failures)
    ticket_evidence_count = sum(1 for risk in result.risks if risk.ticket_id and risk.evidence_quote)

    if case.get("requires_ticket_evidence") and ticket_evidence_count == 0:
        failures.append("expected at least one ticket-evidence risk")
        evidence_ok = False

    if case.get("no_ticket_history") and ticket_evidence_count > 0:
        failures.append("fabricated ticket evidence for no-ticket-history account")
        evidence_ok = False

    unsupported_account_risks = [
        risk for risk in result.risks if not risk.ticket_id and not _risk_supported_by_account_signal(risk, signals)
    ]
    if unsupported_account_risks:
        failures.append("account-level risk is not traceable to deterministic account signals")

    valid_risk_strings = []
    for risk in result.risks:
        if not risk.ticket_id:
            if _risk_supported_by_account_signal(risk, signals):
                valid_risk_strings.append(f"{risk.risk_type} {risk.explanation}".lower())
        else:
            ticket_map = {t["ticket_id"]: t for t in recent}
            if risk.ticket_id in ticket_map and risk.evidence_quote:
                source_text = (
                    f"{ticket_map[risk.ticket_id].get('subject', '')}\n{ticket_map[risk.ticket_id].get('body', '')}"
                )
                if risk.evidence_quote in source_text:
                    valid_risk_strings.append(f"{risk.risk_type} {risk.explanation} {risk.evidence_quote}".lower())

    if case.get("no_ticket_history"):
        valid_risk_strings.append(result.executive_summary.lower())

    combined_valid_text = " ".join(valid_risk_strings)
    matched_terms = sum(1 for term in case["expected_risk_terms"] if term.lower() in combined_valid_text)
    risk_detection = matched_terms / len(case["expected_risk_terms"]) if case["expected_risk_terms"] else 1.0

    if not result.risks and case["expected_risk_terms"] and not case.get("no_ticket_history"):
        risk_detection = 0.0

    criteria = {
        "executive_summary": 1.0 if sentence_ok and result.executive_summary.strip() else 0.0,
        "risk_detection": risk_detection,
        "evidence_correctness": 1.0 if evidence_ok and not unsupported_account_risks else 0.0,
        "tam_talking_points": 1.0
        if result.talking_points and all(point.strip() for point in result.talking_points)
        else 0.0,
        "output_structure": 1.0,
    }
    _append_zero_failures(criteria, failures)
    score = weighted_score(criteria, TASK2_WEIGHTS)
    return _result(case["test_id"], 2, score, criteria, failures)


def run_evaluation(
    task1_runner=None, task2_runner=None, accounts=None, tickets=None, evaluation_mode="mock_validation"
):
    ticket_records = tickets if tickets is not None else load_tickets()
    account_records = accounts if accounts is not None else load_accounts()
    tickets_by_id = {ticket["ticket_id"]: ticket for ticket in ticket_records}
    results = []

    for case in TASK1_CASES:
        ticket = tickets_by_id[case["ticket_id"]]
        output = task1_runner(ticket) if task1_runner else triage_ticket(ticket)
        results.append(evaluate_task1_case(case, output, ticket=ticket))

    for case in TASK2_CASES:
        account_id = case["account_id"]
        output = task2_runner(account_id) if task2_runner else summarize_account_health(account_id)
        results.append(evaluate_task2_case(case, output, accounts=account_records, tickets=ticket_records))

    return build_report(results, evaluation_mode=evaluation_mode)


def build_report(results, evaluation_mode="mock_validation"):
    ordered = sorted(results, key=lambda item: item["test_id"])
    task1 = [item for item in ordered if item["task"] == 1]
    task2 = [item for item in ordered if item["task"] == 2]
    return {
        "evaluation_mode": evaluation_mode,
        "total_tests": len(ordered),
        "passed_tests": sum(1 for item in ordered if item["passed"]),
        "failed_tests": sum(1 for item in ordered if not item["passed"]),
        "average_quality_score": _average(ordered),
        "task1_average_quality_score": _average(task1),
        "task2_average_quality_score": _average(task2),
        "results": ordered,
    }


def write_report(report, path="eval/eval_report.json"):
    report_path = Path(path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(_json_dumps(report), encoding="utf-8")


def _average(items):
    if not items:
        return 0.0
    return round(sum(item["quality_score"] for item in items) / len(items), 4)


def _result(test_id, task, score, criteria, failures):
    rounded_score = round(clamp_score(score), 4)
    return {
        "test_id": test_id,
        "task": task,
        "passed": is_passing(rounded_score, failures),
        "quality_score": rounded_score,
        "criteria": {name: round(clamp_score(value), 4) for name, value in criteria.items()},
        "failures": failures,
    }


def _failed_result(test_id, task, reason, weights):
    criteria = {name: 0.0 for name in weights}
    return _result(test_id, task, 0.0, criteria, [reason])


def _append_zero_failures(criteria, failures):
    for name, value in criteria.items():
        if value <= 0:
            failures.append(f"criterion failed: {name}")


def _json_dumps(value):
    import json

    return json.dumps(value, indent=2, sort_keys=True) + "\n"
