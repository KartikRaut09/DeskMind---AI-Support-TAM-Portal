"""LLM-as-judge rubric for first_response drafts and human-agreement comparison."""

import json

from pydantic import BaseModel, ConfigDict, Field


class JudgeScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accuracy: int = Field(ge=1, le=5)
    groundedness: int = Field(ge=1, le=5)
    tone: int = Field(ge=1, le=5)
    rationale: str = Field(min_length=1)


def build_judge_prompt(ticket: dict, response_draft: str, kb_context: str) -> str:
    return (
        "Score the drafted support first_response from 1 (poor) to 5 (excellent) on:\n"
        "- accuracy: addresses the customer's actual problem correctly\n"
        "- groundedness: stays truthful to ticket facts and KB context with no unsupported promises\n"
        "- tone: empathetic, clear, and concise\n"
        f"Return JSON matching schema: {JudgeScore.model_json_schema()}\n\n"
        f"Ticket subject: {ticket.get('subject', '')}\n"
        f"Ticket body: {ticket.get('body', '')}\n\n"
        f"KB context:\n{kb_context}\n\n"
        f"Draft first_response:\n{response_draft}\n"
    )


def score_response_with_judge(ticket: dict, response_draft: str, kb_context: str, llm_call) -> JudgeScore:
    prompt = build_judge_prompt(ticket, response_draft, kb_context)
    raw = llm_call(prompt)
    if isinstance(raw, JudgeScore):
        return raw
    if isinstance(raw, str):
        raw = json.loads(raw)
    return JudgeScore.model_validate(raw)


def compare_judge_with_human(judge_scores: list[dict], human_scores: list[dict]) -> dict:
    """Compare judge vs human 1-5 scores across accuracy, groundedness, and tone."""
    dims = ("accuracy", "groundedness", "tone")
    if len(judge_scores) != len(human_scores):
        raise ValueError("judge_scores and human_scores must have equal length")
    if not judge_scores:
        return {"count": 0, "exact_agreement": 0.0, "within_one_agreement": 0.0, "mae": 0.0}

    diffs: list[int] = []
    for judge_item, human_item in zip(judge_scores, human_scores):
        for dim in dims:
            diffs.append(abs(int(judge_item[dim]) - int(human_item[dim])))

    total = len(diffs)
    return {
        "count": len(judge_scores),
        "exact_agreement": round(sum(1 for d in diffs if d == 0) / total, 4),
        "within_one_agreement": round(sum(1 for d in diffs if d <= 1) / total, 4),
        "mae": round(sum(diffs) / total, 4),
    }
