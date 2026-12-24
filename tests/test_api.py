import re

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.api.main import app
from app.db.models import AccountBriefRecord, TicketRecord, TriageRecord
from app.db.session import get_db


@pytest.fixture()
def db_session_factory(tmp_path, monkeypatch):
    db_file = tmp_path / "test_deskmind.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setattr("app.config.DATABASE_URL", db_url)

    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(db_url, connect_args={"check_same_thread": False}, future=True)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    yield testing_session, engine

    command.downgrade(alembic_cfg, "base")
    engine.dispose()


@pytest.fixture()
def client(db_session_factory):
    testing_session, _ = db_session_factory

    def _override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_alembic_migration_creates_expected_tables(db_session_factory):
    _, engine = db_session_factory
    tables = set(inspect(engine).get_table_names())
    assert {"tickets", "triage_results", "account_briefs", "eval_runs", "human_review_queue"}.issubset(tables)


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_db_failure_returns_503():
    class _BrokenSession:
        def execute(self, _stmt):
            raise RuntimeError("db down")

    def _broken_db():
        yield _BrokenSession()

    app.dependency_overrides[get_db] = _broken_db
    try:
        with TestClient(app) as test_client:
            response = test_client.get("/health")
        assert response.status_code == 503
        assert "database unavailable" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_post_triage_persists_ticket_and_result(client, db_session_factory, monkeypatch):
    testing_session, _ = db_session_factory

    def fake_llm(prompt):
        path = re.search(r"path: (.+)", prompt).group(1)
        section = re.search(r"section: (.+)", prompt).group(1)
        score = float(re.search(r"score: ([0-9.]+)", prompt).group(1))
        return {
            "product": "CloudSync",
            "product_area": "Integrations",
            "category": "Integration",
            "urgency": "P2",
            "reasoning": "CloudSync webhooks are failing to reach Snowflake.",
            "known_issue": True,
            "knowledge_base": {"matched": True, "path": path, "section": section, "score": score},
            "first_response": "Please verify webhook endpoint allowlisting and share delivery logs.",
        }

    monkeypatch.setattr("app.triage._call_openai", fake_llm)

    payload = {
        "subject": "Webhook from CloudSync not reaching Snowflake",
        "body": "Our CloudSync webhooks are failing to reach Snowflake with 9175 failed requests.",
    }
    response = client.post("/triage", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["product"] == "CloudSync"
    assert data["recommended_team"] == "Integrations Support"
    assert data["known_issue"] is True

    with testing_session() as db:
        tickets = db.query(TicketRecord).all()
        triages = db.query(TriageRecord).all()
        assert len(tickets) == 1
        assert len(triages) == 1
        assert tickets[0].subject == payload["subject"]
        assert triages[0].ticket_pk == tickets[0].id
        assert triages[0].ticket_id == data["ticket_id"]
        assert triages[0].recommended_team == "Integrations Support"


def test_post_triage_demo_mode(client, db_session_factory):
    testing_session, _ = db_session_factory
    response = client.post(
        "/triage",
        params={"demo": True},
        json={
            "subject": "Webhook from CloudSync not reaching Snowflake",
            "body": "Our CloudSync webhooks are not being delivered to Snowflake.",
        },
    )
    assert response.status_code == 200
    assert response.json()["recommended_team"] == "Integrations Support"
    with testing_session() as db:
        assert db.query(TriageRecord).count() == 1


def test_post_triage_rejects_invalid_payload(client):
    response = client.post("/triage", json={"subject": "", "body": "missing subject"})
    assert response.status_code == 422


def test_get_account_health_persists_brief(client, db_session_factory, monkeypatch):
    testing_session, _ = db_session_factory

    def fake_llm(_prompt):
        return {
            "executive_summary": (
                "Omni Consumer Products (ACC-3336) is At Risk with inactive usage and 7 open tickets. "
                "Escalation notes cite 3 P1 tickets and competing vendor evaluation. "
                "Renewal is approaching within 90 days and requires executive follow-up."
            ),
            "risks": [
                {
                    "risk_type": "Operational",
                    "severity": "High",
                    "explanation": "DataBridge Pro experiencing slowness.",
                    "ticket_id": "TKT-10293",
                    "evidence_quote": "DataBridge Pro running extremely slowly for our team",
                }
            ],
            "talking_points": ["Address DataBridge Pro latency in EU-West."],
        }

    monkeypatch.setattr("app.account_health._call_openai", fake_llm)

    response = client.get("/account-health/ACC-3336")
    assert response.status_code == 200
    data = response.json()
    assert data["account_id"] == "ACC-3336"
    assert len(data["risks"]) == 1

    with testing_session() as db:
        briefs = db.query(AccountBriefRecord).all()
        assert len(briefs) == 1
        assert briefs[0].account_id == "ACC-3336"
        assert briefs[0].risks[0]["ticket_id"] == "TKT-10293"


def test_get_account_health_demo_mode(client, db_session_factory):
    testing_session, _ = db_session_factory
    response = client.get("/account-health/ACC-3336", params={"demo": True})
    assert response.status_code == 200
    assert response.json()["account_id"] == "ACC-3336"
    with testing_session() as db:
        assert db.query(AccountBriefRecord).count() == 1


def test_get_account_health_missing_account_returns_404(client):
    response = client.get("/account-health/ACC-DOES-NOT-EXIST", params={"demo": True})
    assert response.status_code == 404
    assert "Account not found" in response.json()["detail"]


def test_graph_product_endpoint(client):
    ok = client.get("/graph/product/CloudSync")
    assert ok.status_code == 200
    body = ok.json()
    assert body["product"] == "CloudSync"
    assert len(body["affected_accounts"]) > 0
    assert any(sec["path"] == "products/cloudsync.md" for sec in body["kb_sections"])

    missing = client.get("/graph/product/NonExistentProduct")
    assert missing.status_code == 404


def test_post_triage_enqueues_human_review_on_p1(client, db_session_factory, monkeypatch):
    from app.db.models import HumanReviewRecord

    testing_session, _ = db_session_factory

    def p1_llm(_prompt):
        return {
            "product": "CloudSync",
            "product_area": "Integrations",
            "category": "Data Loss",
            "urgency": "P1",
            "reasoning": "Critical outage causing data loss.",
            "known_issue": False,
            "knowledge_base": {"matched": False, "path": None, "section": None, "score": None},
            "first_response": "Escalating immediately to Critical Support.",
        }

    monkeypatch.setattr("app.triage._call_openai", p1_llm)
    response = client.post("/triage", json={"subject": "Production data loss", "body": "All records missing."})
    assert response.status_code == 200
    assert response.json()["recommended_team"] == "Critical Support"

    with testing_session() as db:
        rows = db.query(HumanReviewRecord).all()
        assert len(rows) == 1
        assert "p1_escalation" in rows[0].reason
