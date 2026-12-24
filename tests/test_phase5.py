from langgraph.checkpoint.memory import MemorySaver

from app.cache import OptionalRedisCache, make_cache_key
from app.graph import accounts_affected_by_product, build_knowledge_graph, kb_sections_for_product
from app.retrieval import retrieve_kb
from app.workflow import build_triage_graph, run_triage_workflow


class _FakeRedis:
    def __init__(self):
        self.store: dict[str, str] = {}

    def get(self, key: str):
        return self.store.get(key)

    def setex(self, key: str, _ttl: int, value: str):
        self.store[key] = value


def test_langgraph_workflow_persists_checkpoint_and_flags_grounding_failure():
    checkpointer = MemorySaver()

    def hallucinating_llm(_prompt):
        return {
            "product": "CloudSync",
            "product_area": "Integrations",
            "category": "Integration",
            "urgency": "P2",
            "reasoning": "CloudSync webhooks are failing.",
            "known_issue": True,
            "knowledge_base": {
                "matched": True,
                "path": "fake/missing.md",
                "section": "Made Up Section",
                "score": 0.99,
            },
            "first_response": "Checking webhook logs now.",
        }

    out = run_triage_workflow(
        {"subject": "Webhook failure", "body": "CloudSync webhooks are failing."},
        llm_call=hallucinating_llm,
        thread_id="tkt-thread-1",
        checkpointer=checkpointer,
    )
    assert out["needs_review"] is True
    assert "kb_grounding_failed" in out["review_reason"]
    assert out["result"].known_issue is False
    assert out["result"].recommended_team == "Integrations Support"

    compiled = build_triage_graph(llm_call=hallucinating_llm, checkpointer=checkpointer)
    snapshot = compiled.get_state({"configurable": {"thread_id": "tkt-thread-1"}})
    assert snapshot.values["needs_review"] is True


def test_knowledge_graph_contains_all_node_types_and_queries():
    kg = build_knowledge_graph()
    node_types = {data["node_type"] for _, data in kg.nodes(data=True)}
    assert {"Account", "Ticket", "Product", "KBSection", "Team"}.issubset(node_types)

    affected = accounts_affected_by_product("CloudSync", graph=kg)
    assert len(affected) > 0
    sections = kb_sections_for_product("CloudSync", graph=kg)
    assert any(sec["path"] == "products/cloudsync.md" for sec in sections)
    assert accounts_affected_by_product("UnknownProduct", graph=kg) == []
    assert kb_sections_for_product("UnknownProduct", graph=kg) == []


class _DownRedis:
    def get(self, _key: str):
        raise ConnectionError("redis connection refused")

    def setex(self, _key: str, _ttl: int, _value: str):
        raise ConnectionError("redis connection refused")


def test_optional_redis_cache_hits_misses_and_noop_when_disabled():
    disabled = OptionalRedisCache(url=None)
    assert disabled.enabled is False
    assert disabled.get_json("kb", "query") is None
    disabled.set_json("kb", "query", {"a": 1})

    fake_redis = _FakeRedis()
    cache = OptionalRedisCache(client=fake_redis, ttl_seconds=60)
    assert cache.enabled is True
    assert make_cache_key("kb", "alpha") == make_cache_key("kb", "alpha")
    assert make_cache_key("kb", "alpha") != make_cache_key("kb", "beta")

    first = retrieve_kb("CloudSync webhook Snowflake", top_k=3, cache_client=cache)
    second = retrieve_kb("CloudSync webhook Snowflake", top_k=3, cache_client=cache)
    assert first == second
    assert cache.misses == 1
    assert cache.hits == 1
    assert cache.errors == 0


def test_optional_redis_cache_falls_back_when_redis_is_down():
    down_cache = OptionalRedisCache(client=_DownRedis(), ttl_seconds=60)
    results = retrieve_kb("CloudSync webhook Snowflake", top_k=3, cache_client=down_cache)
    assert len(results) > 0
    assert down_cache.hits == 0
    assert down_cache.errors == 2
