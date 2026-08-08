import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.data import get_account, load_accounts, load_tickets, parse_ticket_timestamp
from app.schemas import AccountHealthLLMResult, AccountHealthResult


PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "account_health_v1.txt"
RISK_KEYWORDS = (
    "urgent",
    "critical",
    "blocked",
    "business continuity",
    "escalate",
    "p1",
    "failed",
    "failing",
    "not working",
    "missing",
    "unacceptable",
    "slow",
    "timeout",
    "timing out",
    "outage",
    "frustration",
    "competing vendor",
)
UNRESOLVED_STATUSES = {"Open", "In Progress", "Pending Customer"}


def count_sentences(text):
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    if not sentences:
        sentences = [part for part in re.split(r"[.!?]+\s*", text.strip()) if part]
    return len(sentences)


def validate_executive_summary(text):
    sentence_count = count_sentences(text)
    if sentence_count < 3 or sentence_count > 5:
        raise ValueError("executive_summary must contain 3-5 sentences")


# The dataset is static; anchor the 90-day window to its latest ticket timestamp, not wall-clock time.
def get_reference_date(tickets=None):
    ticket_records = tickets if tickets is not None else load_tickets()
    if not ticket_records:
        return datetime(1970, 1, 1, tzinfo=timezone.utc)
    return max(parse_ticket_timestamp(ticket["created_at"]) for ticket in ticket_records)


def get_recent_account_tickets(account_id, tickets=None, reference_date=None, days=90):
    ticket_records = tickets if tickets is not None else load_tickets()
    anchor = reference_date or get_reference_date(ticket_records)
    cutoff = anchor - timedelta(days=days)
    recent = []

    for ticket in ticket_records:
        created_at = parse_ticket_timestamp(ticket["created_at"])
        if ticket.get("account_id") == account_id and cutoff <= created_at <= anchor:
            recent.append(ticket)

    return sorted(
        recent,
        key=lambda ticket: (parse_ticket_timestamp(ticket["created_at"]), ticket["ticket_id"]),
        reverse=True,
    )


def _parse_account_date(value):
    if not value:
        return None
    return datetime.fromisoformat(value).date()


def calculate_account_signals(account, recent_tickets, reference_date):
    renewal_date = _parse_account_date(account.get("renewal_date"))
    days_to_renewal = None
    if renewal_date:
        days_to_renewal = (renewal_date - reference_date.date()).days

    unresolved = [ticket for ticket in recent_tickets if ticket.get("status") in UNRESOLVED_STATUSES]
    recent_p1 = [ticket for ticket in recent_tickets if ticket.get("urgency") == "P1"]
    signals = {
        "reference_date": reference_date.isoformat(),
        "reference_date_strategy": "max ticket created_at in supplied tickets.json",
        "account_health_status": account.get("health_status"),
        "usage_trend": account.get("usage_trend"),
        "account_open_ticket_count_field": account.get("open_tickets"),
        "account_p1_tickets_last_30d_field": account.get("p1_tickets_last_30d"),
        "recent_ticket_count": len(recent_tickets),
        "recent_unresolved_ticket_count": len(unresolved),
        "recent_p1_ticket_count": len(recent_p1),
        "nps_score": account.get("nps_score"),
        "last_login_days_ago": account.get("last_login_days_ago"),
        "days_to_renewal_from_reference_date": days_to_renewal,
        "escalation_notes": account.get("escalation_notes") or [],
        "no_matching_ticket_history": len(recent_tickets) == 0,
        "flags": [],
    }

    if account.get("health_status") in {"At Risk", "Churning"}:
        signals["flags"].append(f"Account health is {account.get('health_status')}.")
    if account.get("usage_trend") in {"Declining", "Inactive"}:
        signals["flags"].append(f"Usage trend is {account.get('usage_trend')}.")
    if (account.get("open_tickets") or 0) >= 5:
        signals["flags"].append("Account record shows elevated open ticket volume.")
    if (account.get("p1_tickets_last_30d") or 0) > 0:
        signals["flags"].append("Account record shows recent P1 ticket activity.")
    if len(unresolved) > 0:
        signals["flags"].append("Recent matching tickets include unresolved work.")
    if len(recent_p1) > 0:
        signals["flags"].append("Recent matching tickets include P1 urgency.")
    if account.get("nps_score") is not None and account.get("nps_score") <= 6:
        signals["flags"].append("NPS is neutral or detractor-level.")
    if account.get("last_login_days_ago") is not None and account.get("last_login_days_ago") >= 30:
        signals["flags"].append("Recent login activity is stale.")
    if days_to_renewal is not None and days_to_renewal <= 90:
        signals["flags"].append("Renewal is within 90 days of the dataset reference date.")
    if signals["escalation_notes"]:
        signals["flags"].append("Account escalation notes are present.")
    if not recent_tickets:
        signals["flags"].append("No matching ticket history is available for this account ID.")

    return signals


def _quote_candidates(ticket):
    chunks = [ticket.get("subject", "")]
    for line in ticket.get("body", "").splitlines():
        line = line.strip()
        if line:
            chunks.extend(part.strip() for part in re.split(r"(?<=[.!?])\s+", line) if part.strip())

    quotes = []
    for chunk in chunks:
        lower = chunk.lower()
        if any(keyword in lower for keyword in RISK_KEYWORDS):
            quotes.append(chunk)
    return quotes


def extract_ticket_evidence(recent_tickets):
    evidence = []
    for ticket in recent_tickets:
        for quote in _quote_candidates(ticket)[:2]:
            evidence.append(
                {
                    "ticket_id": ticket["ticket_id"],
                    "subject": ticket.get("subject"),
                    "quote": quote,
                }
            )
    return sorted(evidence, key=lambda item: (item["ticket_id"], item["quote"]))


def _slim_ticket(ticket):
    return {
        "ticket_id": ticket.get("ticket_id"),
        "created_at": ticket.get("created_at"),
        "status": ticket.get("status"),
        "urgency": ticket.get("urgency"),
        "category": ticket.get("category"),
        "product": ticket.get("product"),
        "product_area": ticket.get("product_area"),
        "subject": ticket.get("subject"),
        "body": ticket.get("body"),
    }


def build_account_health_prompt(account, signals, recent_tickets, evidence):
    template = PROMPT_PATH.read_text(encoding="utf-8")
    replacements = {
        "{{ACCOUNT_SUMMARY}}": json.dumps(account, indent=2, sort_keys=True),
        "{{ACCOUNT_SIGNALS}}": json.dumps(signals, indent=2, sort_keys=True),
        "{{RECENT_TICKETS}}": json.dumps([_slim_ticket(ticket) for ticket in recent_tickets], indent=2, sort_keys=True),
        "{{EVIDENCE_QUOTES}}": json.dumps(evidence, indent=2, sort_keys=True),
    }
    for token, value in replacements.items():
        template = template.replace(token, value)
    return template


def _call_openai(prompt):
    from openai import OpenAI
    from app.config import GROQ_API_KEY, GROQ_BASE_URL, GROQ_MODEL, OPENAI_API_KEY, OPENAI_MODEL

    api_key = GROQ_API_KEY or OPENAI_API_KEY
    base_url = GROQ_BASE_URL if GROQ_API_KEY else None
    model = GROQ_MODEL if GROQ_API_KEY else OPENAI_MODEL

    client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)

    if base_url:
        schema_instruction = (
            "You are an expert TAM account health AI. You must return ONLY a single valid JSON object strictly matching this schema:\n"
            f"{AccountHealthLLMResult.model_json_schema()}\n"
            "Executive summary must be 3 to 5 sentences. Any ticket_id and evidence_quote in risks must be exact copies from the provided evidence quotes. Do not include any Markdown code fences or extra text."
        )
        response = client.chat.completions.create(
            model=model,
            temperature=0,
            messages=[
                {"role": "system", "content": schema_instruction},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )
        import json

        content = response.choices[0].message.content.strip()
        data = json.loads(content)
        for risk in data.get("risks", []):
            if isinstance(risk, dict):
                if risk.get("ticket_id") in ("null", "None", ""):
                    risk["ticket_id"] = None
                if risk.get("evidence_quote") in ("null", "None", ""):
                    risk["evidence_quote"] = None
        return AccountHealthLLMResult.model_validate(data)
    else:
        response = client.beta.chat.completions.parse(
            model=model,
            temperature=0,
            messages=[
                {"role": "system", "content": "Return only the requested structured account-health brief."},
                {"role": "user", "content": prompt},
            ],
            response_format=AccountHealthLLMResult,
        )
        return response.choices[0].message.parsed


def _normalize_llm_result(raw_result):
    if isinstance(raw_result, AccountHealthLLMResult):
        return raw_result
    return AccountHealthLLMResult.model_validate(raw_result)


def _validate_risk_evidence(risks, recent_tickets):
    ticket_text = {
        ticket["ticket_id"]: f"{ticket.get('subject', '')}\n{ticket.get('body', '')}"
        for ticket in recent_tickets
    }
    for risk in risks:
        if risk.ticket_id and risk.evidence_quote:
            if risk.ticket_id not in ticket_text or risk.evidence_quote not in ticket_text[risk.ticket_id]:
                raise ValueError("risk evidence_quote must be copied from the referenced recent ticket")


def summarize_account_health(account_id, llm_call=None, accounts=None, tickets=None):
    account_records = accounts if accounts is not None else load_accounts()
    ticket_records = tickets if tickets is not None else load_tickets()
    account = get_account(account_id, account_records)
    if account is None:
        raise ValueError(f"Account not found: {account_id}")

    reference_date = get_reference_date(ticket_records)
    recent_tickets = get_recent_account_tickets(account_id, ticket_records, reference_date=reference_date)
    signals = calculate_account_signals(account, recent_tickets, reference_date)
    evidence = extract_ticket_evidence(recent_tickets)
    prompt = build_account_health_prompt(account, signals, recent_tickets, evidence)
    llm_result = _normalize_llm_result((llm_call or _call_openai)(prompt))

    validate_executive_summary(llm_result.executive_summary)
    _validate_risk_evidence(llm_result.risks, recent_tickets)

    return AccountHealthResult(
        account_id=account_id,
        executive_summary=llm_result.executive_summary,
        risks=llm_result.risks,
        talking_points=llm_result.talking_points,
    )


