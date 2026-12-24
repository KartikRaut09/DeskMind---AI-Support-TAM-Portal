"""LangGraph triage workflow with deterministic guardrails and MemorySaver checkpointer."""

from typing import Callable, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app import triage as triage_module
from app.retrieval import retrieve_kb
from app.routing import route_ticket
from app.schemas import KnowledgeBaseMatch, TicketInput, TriageLLMResult, TriageResult


class TriageState(TypedDict, total=False):
    raw_ticket: TicketInput | dict | str
    ticket: TicketInput
    ticket_id: str
    kb_results: list[dict]
    llm_result: TriageLLMResult
    kb_match: KnowledgeBaseMatch
    grounding_failed: bool
    recommended_team: str
    needs_review: bool
    review_reason: str | None
    result: TriageResult


def build_triage_graph(llm_call: Callable[[str], object] | None = None, checkpointer=None):
    def normalize_node(state: TriageState) -> dict:
        raw = state["raw_ticket"]
        validated = triage_module._validate_ticket(raw)
        source_id = raw.get("ticket_id") if isinstance(raw, dict) else None
        return {"ticket": validated, "ticket_id": source_id or triage_module._local_ticket_id(validated)}

    def retrieve_node(state: TriageState) -> dict:
        ticket = state["ticket"]
        return {"kb_results": retrieve_kb(f"{ticket.subject}\n{ticket.body}", top_k=3)}

    def triage_node(state: TriageState) -> dict:
        prompt = triage_module.build_triage_prompt(state["ticket"], state["kb_results"])
        parsed = triage_module._normalize_llm_result((llm_call or triage_module._call_openai)(prompt))
        return {"llm_result": parsed}

    def ground_check_node(state: TriageState) -> dict:
        llm_result = state["llm_result"]
        kb_match = triage_module._trusted_kb_match(llm_result, state["kb_results"])
        grounding_failed = bool(llm_result.known_issue and not kb_match.matched)
        return {"kb_match": kb_match, "grounding_failed": grounding_failed}

    def route_node(state: TriageState) -> dict:
        llm_result = state["llm_result"]
        team = route_ticket(
            product=llm_result.product,
            category=llm_result.category,
            product_area=llm_result.product_area,
            urgency=llm_result.urgency,
        )
        return {"recommended_team": team}

    def review_gate_node(state: TriageState) -> dict:
        llm_result = state["llm_result"]
        reasons: list[str] = []
        if state["grounding_failed"]:
            reasons.append("kb_grounding_failed")
        if llm_result.urgency == "P1":
            reasons.append("p1_escalation")
        result = TriageResult(
            ticket_id=state["ticket_id"],
            product=llm_result.product,
            product_area=llm_result.product_area,
            category=llm_result.category,
            urgency=llm_result.urgency,
            reasoning=llm_result.reasoning,
            known_issue=state["kb_match"].matched,
            knowledge_base=state["kb_match"],
            recommended_team=state["recommended_team"],
            first_response=llm_result.first_response,
        )
        return {
            "needs_review": bool(reasons),
            "review_reason": ",".join(reasons) if reasons else None,
            "result": result,
        }

    graph = StateGraph(TriageState)
    graph.add_node("normalize", normalize_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("triage", triage_node)
    graph.add_node("ground_check", ground_check_node)
    graph.add_node("route", route_node)
    graph.add_node("review_gate", review_gate_node)

    graph.add_edge(START, "normalize")
    graph.add_edge("normalize", "retrieve")
    graph.add_edge("retrieve", "triage")
    graph.add_edge("triage", "ground_check")
    graph.add_edge("ground_check", "route")
    graph.add_edge("route", "review_gate")
    graph.add_edge("review_gate", END)

    return graph.compile(checkpointer=checkpointer or MemorySaver())


def run_triage_workflow(
    ticket: TicketInput | dict | str,
    llm_call: Callable[[str], object] | None = None,
    thread_id: str | None = None,
    checkpointer=None,
) -> dict:
    app_graph = build_triage_graph(llm_call=llm_call, checkpointer=checkpointer)
    config = {"configurable": {"thread_id": thread_id or "default"}}
    final_state = app_graph.invoke({"raw_ticket": ticket}, config=config)
    return {
        "result": final_state["result"],
        "needs_review": final_state["needs_review"],
        "review_reason": final_state["review_reason"],
    }
