import hashlib
from pathlib import Path

from app.retrieval import retrieve_kb
from app.routing import route_ticket
from app.schemas import KnowledgeBaseMatch, TicketInput, TriageLLMResult, TriageResult


PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "triage_v1.txt"
KNOWN_ISSUE_MIN_SCORE = 0.20


def _local_ticket_id(ticket):
    raw = f"{ticket.subject}\n{ticket.body}".encode("utf-8")
    return "LOCAL-" + hashlib.sha1(raw).hexdigest()[:10].upper()


def _validate_ticket(ticket):
    if isinstance(ticket, TicketInput):
        return ticket
    if isinstance(ticket, str):
        cleaned = ticket.strip()
        if not cleaned:
            raise ValueError("Ticket text cannot be empty")
        return TicketInput(subject="Incoming support ticket", body=cleaned)
    if isinstance(ticket, dict):
        return TicketInput.model_validate({"subject": ticket.get("subject"), "body": ticket.get("body")})
    raise TypeError(f"Expected TicketInput, dict, or str, got {type(ticket).__name__}")


def _format_kb_context(results):
    if not results:
        return "No knowledge-base matches were retrieved."

    blocks = []
    for index, result in enumerate(results, start=1):
        blocks.append(
            "\n".join(
                [
                    f"[{index}] path: {result['path']}",
                    f"section: {result['section']}",
                    f"score: {result['score']:.6f}",
                    "content:",
                    result["content"],
                ]
            )
        )
    return "\n\n---\n\n".join(blocks)


def build_triage_prompt(ticket, kb_results):
    validated = _validate_ticket(ticket)
    template = PROMPT_PATH.read_text(encoding="utf-8")
    return (
        template.replace("{{TICKET_SUBJECT}}", validated.subject)
        .replace("{{TICKET_BODY}}", validated.body)
        .replace("{{KB_CONTEXT}}", _format_kb_context(kb_results))
    )


def _call_openai(prompt):
    from openai import OpenAI
    from app.config import GROQ_API_KEY, GROQ_BASE_URL, GROQ_MODEL, OPENAI_API_KEY, OPENAI_MODEL

    api_key = GROQ_API_KEY or OPENAI_API_KEY
    base_url = GROQ_BASE_URL if GROQ_API_KEY else None
    model = GROQ_MODEL if GROQ_API_KEY else OPENAI_MODEL

    client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)

    if base_url:
        schema_instruction = (
            "You are an expert support triage AI. You must return ONLY a single valid JSON object strictly matching this schema:\n"
            f"{TriageLLMResult.model_json_schema()}\n"
            "Do not include any Markdown code fences or extra text."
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
        if isinstance(data.get("knowledge_base"), dict):
            if data["knowledge_base"].get("score") in ("null", "None", ""):
                data["knowledge_base"]["score"] = None
            if data["knowledge_base"].get("path") in ("null", "None", ""):
                data["knowledge_base"]["path"] = None
            if data["knowledge_base"].get("section") in ("null", "None", ""):
                data["knowledge_base"]["section"] = None
        return TriageLLMResult.model_validate(data)
    else:
        response = client.beta.chat.completions.parse(
            model=model,
            temperature=0,
            messages=[
                {"role": "system", "content": "Return only the requested structured triage object."},
                {"role": "user", "content": prompt},
            ],
            response_format=TriageLLMResult,
        )
        return response.choices[0].message.parsed


def _normalize_llm_result(raw_result):
    if isinstance(raw_result, TriageLLMResult):
        return raw_result
    return TriageLLMResult.model_validate(raw_result)


def _trusted_kb_match(llm_result, kb_results):
    match = llm_result.knowledge_base
    if not llm_result.known_issue or not match.matched:
        return KnowledgeBaseMatch(matched=False)

    for result in kb_results:
        if (
            result["path"] == match.path
            and result["section"] == match.section
            and result["score"] >= KNOWN_ISSUE_MIN_SCORE
        ):
            return KnowledgeBaseMatch(
                matched=True,
                path=result["path"],
                section=result["section"],
                score=float(result["score"]),
            )

    return KnowledgeBaseMatch(matched=False)


def triage_ticket(ticket, llm_call=None):
    validated = _validate_ticket(ticket)
    kb_results = retrieve_kb(f"{validated.subject}\n{validated.body}", top_k=3)
    prompt = build_triage_prompt(validated, kb_results)
    llm_result = _normalize_llm_result((llm_call or _call_openai)(prompt))
    kb_match = _trusted_kb_match(llm_result, kb_results)
    recommended_team = route_ticket(
        product=llm_result.product,
        category=llm_result.category,
        product_area=llm_result.product_area,
        urgency=llm_result.urgency,
    )

    source_id = ticket.get("ticket_id") if isinstance(ticket, dict) else None
    return TriageResult(
        ticket_id=source_id or _local_ticket_id(validated),
        product=llm_result.product,
        product_area=llm_result.product_area,
        category=llm_result.category,
        urgency=llm_result.urgency,
        reasoning=llm_result.reasoning,
        known_issue=kb_match.matched,
        knowledge_base=kb_match,
        recommended_team=recommended_team,
        first_response=llm_result.first_response,
    )
