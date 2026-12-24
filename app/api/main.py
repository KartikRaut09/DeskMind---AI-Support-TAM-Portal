from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.account_health import summarize_account_health
from app.db.models import AccountBriefRecord, HumanReviewRecord, TicketRecord, TriageRecord
from app.db.session import get_db
from app.graph import accounts_affected_by_product, kb_sections_for_product
from app.main import mock_task1_llm, mock_task2_llm
from app.schemas import AccountHealthResult, TicketInput, TriageResult
from app.workflow import run_triage_workflow

app = FastAPI(title="DeskMind API", version="2.0.0")


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"database unavailable: {exc}") from exc
    return {"status": "ok"}


@app.post("/triage", response_model=TriageResult)
def triage(
    payload: TicketInput,
    demo: bool = Query(default=False, description="Use deterministic offline mock LLM"),
    db: Session = Depends(get_db),
):
    llm_call = mock_task1_llm if demo else None
    workflow_out = run_triage_workflow(payload, llm_call=llm_call)
    result: TriageResult = workflow_out["result"]

    ticket_row = TicketRecord(
        ticket_id=result.ticket_id,
        subject=payload.subject,
        body=payload.body,
    )
    db.add(ticket_row)
    db.flush()

    triage_row = TriageRecord(
        ticket_pk=ticket_row.id,
        ticket_id=result.ticket_id,
        product=result.product,
        product_area=result.product_area,
        category=result.category,
        urgency=result.urgency,
        reasoning=result.reasoning,
        known_issue=result.known_issue,
        kb_matched=result.knowledge_base.matched,
        kb_path=result.knowledge_base.path,
        kb_section=result.knowledge_base.section,
        kb_score=result.knowledge_base.score,
        recommended_team=result.recommended_team,
        first_response=result.first_response,
    )
    db.add(triage_row)
    if workflow_out["needs_review"] and workflow_out["review_reason"]:
        db.add(HumanReviewRecord(ticket_id=result.ticket_id, reason=workflow_out["review_reason"]))
    db.commit()
    return result


@app.get("/account-health/{account_id}", response_model=AccountHealthResult)
def account_health(
    account_id: str,
    demo: bool = Query(default=False, description="Use deterministic offline mock LLM"),
    db: Session = Depends(get_db),
):
    llm_call = mock_task2_llm if demo else None
    try:
        result = summarize_account_health(account_id, llm_call=llm_call)
    except ValueError as exc:
        if "Account not found" in str(exc):
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    brief_row = AccountBriefRecord(
        account_id=result.account_id,
        executive_summary=result.executive_summary,
        risks=[risk.model_dump() for risk in result.risks],
        talking_points=list(result.talking_points),
    )
    db.add(brief_row)
    db.commit()
    return result


@app.get("/graph/product/{product}")
def graph_product(product: str):
    affected_accounts = accounts_affected_by_product(product)
    kb_sections = kb_sections_for_product(product)
    if not affected_accounts and not kb_sections:
        raise HTTPException(status_code=404, detail=f"Product not found in knowledge graph: {product}")
    return {
        "product": product,
        "affected_accounts": affected_accounts,
        "kb_sections": kb_sections,
    }
