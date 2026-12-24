import argparse

from app.account_health import summarize_account_health
from app.config import LLM_API_KEY, LLM_MODEL
from app.data import load_accounts, load_knowledge_base, load_tickets
from app.schemas import AccountHealthLLMResult, AccountRisk, TriageLLMResult
from app.triage import triage_ticket


def _mock_task1_llm(_prompt):
    return TriageLLMResult(
        product="CloudSync",
        product_area="Integrations",
        category="Integration",
        urgency="P2",
        reasoning="Ticket reports CloudSync webhook delivery failures to Snowflake affecting thousands of events.",
        known_issue=True,
        knowledge_base={
            "matched": True,
            "path": "troubleshooting/performance-and-integrations.md",
            "section": "Troubleshooting: Integration Issues > Common Integration Errors",
            "score": 0.40,
        },
        first_response=(
            "Thanks for reaching out. We are investigating the CloudSync webhook delivery failure to Snowflake. "
            "Please verify IP allowlisting and network rules while our integrations team reviews your logs."
        ),
    )


def _mock_task2_llm(_prompt):
    return AccountHealthLLMResult(
        executive_summary=(
            "Omni Consumer Products (ACC-3336) is currently in an At Risk state with an Inactive usage trend "
            "and 7 open tickets. Recent escalation notes indicate 3 consecutive P1 tickets in the last 30 days "
            "and the customer is evaluating competing vendors. Contract renewal is approaching within 90 days, "
            "requiring proactive executive intervention."
        ),
        risks=[
            AccountRisk(
                risk_type="Operational",
                severity="High",
                explanation="DataBridge Pro experiencing severe performance degradation.",
                ticket_id="TKT-10293",
                evidence_quote="DataBridge Pro running extremely slowly for our team",
            ),
            AccountRisk(
                risk_type="Churn",
                severity="Critical",
                explanation="Decision maker considering competing vendor evaluation with inactive usage trend.",
                ticket_id=None,
                evidence_quote=None,
            ),
        ],
        talking_points=[
            "Address the recent DataBridge Pro performance degradation in EU-West.",
            "Review customer satisfaction drivers and address competing vendor evaluation.",
            "Align on renewal timeline scheduled within the next 89 days.",
        ],
    )


def main():
    parser = argparse.ArgumentParser(description="DeskMind — AI Support & TAM Demo")
    parser.add_argument(
        "--demo", action="store_true", help="Run deterministic offline demonstration without calling live API"
    )
    args = parser.parse_args()

    tickets = load_tickets()
    accounts = load_accounts()
    knowledge_base = load_knowledge_base()

    print("==================================================")
    print("DESKMIND — AI SUPPORT & TAM SYSTEM DEMO")
    print("==================================================")
    print(f"[*] Loaded {len(tickets)} support tickets from data/tickets.json")
    print(f"[*] Loaded {len(accounts)} customer accounts from data/accounts.json")
    print(f"[*] Loaded {len(knowledge_base)} knowledge-base documents from knowledge-base/\n")

    use_demo = args.demo or not bool(LLM_API_KEY)
    mode_str = "OFFLINE DEMO (Deterministic)" if use_demo else f"LIVE LLM ({LLM_MODEL})"
    print(f"[*] Execution Mode: {mode_str}\n")

    # Task 1: Triage Sample Demonstration
    sample_ticket = next(t for t in tickets if t["ticket_id"] == "TKT-10002")
    print("--------------------------------------------------")
    print("TASK 1: INTELLIGENT TICKET TRIAGE DEMONSTRATION")
    print("--------------------------------------------------")
    print(f"Sample Ticket ID : {sample_ticket['ticket_id']}")
    print(f"Subject          : {sample_ticket['subject']}")
    print(f"Body snippet     : {sample_ticket['body'][:120]}...\n")

    t1_llm = _mock_task1_llm if use_demo else None
    triage_result = triage_ticket(sample_ticket, llm_call=t1_llm)
    print("Triaged Result:")
    print(triage_result.model_dump_json(indent=2))
    print()

    # Task 2: Account Health Sample Demonstration
    sample_account_id = "ACC-3336"
    sample_acc = next(a for a in accounts if a["account_id"] == sample_account_id)
    print("--------------------------------------------------")
    print("TASK 2: TAM ACCOUNT HEALTH BRIEF DEMONSTRATION")
    print("--------------------------------------------------")
    print(f"Sample Account ID: {sample_acc['account_id']} ({sample_acc.get('company')})")
    print(f"Health Status    : {sample_acc.get('health_status')}")
    print(f"Usage Trend      : {sample_acc.get('usage_trend')}\n")

    t2_llm = _mock_task2_llm if use_demo else None
    account_health_result = summarize_account_health(sample_account_id, llm_call=t2_llm)
    print("Account Health Brief:")
    print(account_health_result.model_dump_json(indent=2))
    print("\n[+] Demo execution completed successfully.")


if __name__ == "__main__":
    main()
