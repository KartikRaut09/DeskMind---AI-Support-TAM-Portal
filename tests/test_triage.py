import re

import pytest
from pydantic import ValidationError

from app.data import load_tickets
from app.retrieval import retrieve_kb
from app.routing import route_ticket
from app.schemas import KnowledgeBaseMatch, TicketInput, TriageLLMResult
from app.triage import build_triage_prompt, triage_ticket

BASE_LLM_RESULT = {
    "product": "CloudSync",
    "product_area": "Integrations",
    "category": "Integration",
    "urgency": "P2",
    "reasoning": "The ticket reports webhook delivery failures affecting an integration.",
    "known_issue": False,
    "knowledge_base": {"matched": False, "path": None, "section": None, "score": None},
    "first_response": (
        "Thanks for reporting the webhook delivery issue. Please confirm the endpoint is reachable "
        "from the platform and share recent webhook logs."
    ),
}


def test_valid_ticket_input():
    ticket = TicketInput(subject="Webhook failure", body="CloudSync webhooks are not reaching Snowflake.")

    assert ticket.subject == "Webhook failure"
    assert ticket.body.startswith("CloudSync")


def test_invalid_empty_subject():
    with pytest.raises(ValidationError):
        TicketInput(subject="", body="The body is present.")


def test_invalid_empty_body():
    with pytest.raises(ValidationError):
        TicketInput(subject="Subject is present", body="")


def test_valid_urgency_values():
    for urgency in ["P1", "P2", "P3", "P4"]:
        result = TriageLLMResult.model_validate({**BASE_LLM_RESULT, "urgency": urgency})
        assert result.urgency == urgency


def test_invalid_urgency_rejected():
    with pytest.raises(ValidationError):
        TriageLLMResult.model_validate({**BASE_LLM_RESULT, "urgency": "P0"})


def test_matched_kb_requires_reference_fields():
    with pytest.raises(ValidationError):
        KnowledgeBaseMatch.model_validate({"matched": True})


def test_routing_behavior():
    assert (
        route_ticket(product="CloudSync", category="Integration", product_area="Integrations") == "Integrations Support"
    )
    assert route_ticket(product="SecureVault", category="Bug", product_area="SSO") == "Security Support"
    assert (
        route_ticket(product="AnalyticsHub", category="Performance", product_area="Dashboard") == "Performance Support"
    )
    assert (
        route_ticket(product="DataBridge Pro", category="Data Loss", product_area="Pipeline Monitoring")
        == "Critical Support"
    )
    assert route_ticket(product="Unknown", category="Bug", product_area="Unknown") == "Technical Support"


def test_kb_context_is_included_in_prompt():
    ticket = {
        "subject": "SAML SSO new users cannot authenticate",
        "body": "New users cannot authenticate after SSO setup because group mapping appears missing.",
    }
    kb_results = retrieve_kb(f"{ticket['subject']}\n{ticket['body']}", top_k=3)
    prompt = build_triage_prompt(ticket, kb_results)

    assert ticket["subject"] in prompt
    assert ticket["body"] in prompt
    assert "Retrieved KB context" in prompt
    assert kb_results[0]["path"] in prompt
    assert kb_results[0]["section"] in prompt


def test_malformed_llm_output_is_rejected():
    def bad_llm(_prompt):
        return {**BASE_LLM_RESULT, "urgency": "P0"}

    with pytest.raises(ValidationError):
        triage_ticket({"subject": "Webhook failure", "body": "Webhook delivery is failing."}, llm_call=bad_llm)


def test_mocked_end_to_end_triage():
    ticket = next(ticket for ticket in load_tickets() if ticket["ticket_id"] == "TKT-10002")

    def fake_llm(prompt):
        path = re.search(r"path: (.+)", prompt).group(1)
        section = re.search(r"section: (.+)", prompt).group(1)
        score = float(re.search(r"score: ([0-9.]+)", prompt).group(1))
        return {
            "product": "CloudSync",
            "product_area": "Integrations",
            "category": "Integration",
            "urgency": "P2",
            "reasoning": (
                "The ticket reports CloudSync webhooks not reaching Snowflake with thousands of failed deliveries."
            ),
            "known_issue": True,
            "knowledge_base": {"matched": True, "path": path, "section": section, "score": score},
            "first_response": (
                "Thanks for reporting the CloudSync webhook delivery issue. Please verify endpoint allowlisting "
                "and share the recent webhook logs so support can compare them with the integration "
                "troubleshooting guidance."
            ),
        }

    result = triage_ticket(ticket, llm_call=fake_llm)

    assert result.ticket_id == "TKT-10002"
    assert result.category == "Integration"
    assert result.urgency == "P2"
    assert result.known_issue is True
    assert result.knowledge_base.path
    assert result.recommended_team == "Integrations Support"
    assert "webhook" in result.first_response.lower()


def test_untrusted_kb_match_is_not_fabricated():
    def fake_llm(_prompt):
        return {
            **BASE_LLM_RESULT,
            "known_issue": True,
            "knowledge_base": {
                "matched": True,
                "path": "made-up.md",
                "section": "Invented Section",
                "score": 0.99,
            },
        }

    result = triage_ticket({"subject": "Webhook failure", "body": "Webhook delivery is failing."}, llm_call=fake_llm)

    assert result.known_issue is False
    assert result.knowledge_base == KnowledgeBaseMatch(matched=False)


def test_weak_retrieval_match_does_not_establish_known_issue():
    def fake_llm(prompt):
        path = re.search(r"path: (.+)", prompt).group(1)
        section = re.search(r"section: (.+)", prompt).group(1)
        score = float(re.search(r"score: ([0-9.]+)", prompt).group(1))
        return {
            **BASE_LLM_RESULT,
            "known_issue": True,
            "knowledge_base": {"matched": True, "path": path, "section": section, "score": score},
        }

    result = triage_ticket(
        {"subject": "random vague issue", "body": "things are weird"},
        llm_call=fake_llm,
    )

    assert result.known_issue is False
    assert result.knowledge_base == KnowledgeBaseMatch(matched=False)


def test_raw_string_ticket_input():
    """Requirement: Task 1 triage_ticket accepts raw free-text string as input."""

    def fake_llm(_prompt):
        return {
            **BASE_LLM_RESULT,
            "product": "WorkflowEngine",
            "product_area": "Authentication",
            "category": "Bug",
            "urgency": "P2",
        }

    raw_text = "Users cannot authenticate through Azure AD SSO on WorkflowEngine. Error: INVALID_CONFIGURATION."
    result = triage_ticket(raw_text, llm_call=fake_llm)
    assert result.product == "WorkflowEngine"
    assert result.category == "Bug"
    assert result.urgency == "P2"
    assert result.ticket_id.startswith("LOCAL-")


def test_empty_raw_string_ticket_rejected():
    """Empty or whitespace-only raw string is rejected."""
    with pytest.raises(ValueError):
        triage_ticket("")

    with pytest.raises(ValueError):
        triage_ticket("   \n\t  ")


def test_dict_ticket_input_still_works():
    """Existing dictionary input continues to work."""

    def fake_llm(_prompt):
        return BASE_LLM_RESULT

    result = triage_ticket({"subject": "Webhook failure", "body": "CloudSync webhooks failing."}, llm_call=fake_llm)
    assert result.product == "CloudSync"
    assert result.category == "Integration"


def test_ticket_input_object_still_works():
    """Existing TicketInput object continues to work."""

    def fake_llm(_prompt):
        return BASE_LLM_RESULT

    input_obj = TicketInput(subject="Webhook failure", body="CloudSync webhooks failing.")
    result = triage_ticket(input_obj, llm_call=fake_llm)
    assert result.product == "CloudSync"
    assert result.category == "Integration"
