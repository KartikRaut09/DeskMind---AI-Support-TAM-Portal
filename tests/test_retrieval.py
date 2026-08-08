from app.retrieval import build_kb_index, retrieve_kb


def test_kb_is_indexed_successfully():
    chunks, vectorizer, matrix = build_kb_index()

    assert chunks
    assert vectorizer.vocabulary_
    assert matrix.shape[0] == len(chunks)


def test_databridge_query_retrieves_databridge_document():
    results = retrieve_kb("DataBridge Pro pipeline stopped processing heartbeat connector", top_k=3)

    assert any(result["path"] == "products/databridge-pro.md" for result in results)


def test_authentication_sso_query_retrieves_authentication_document():
    results = retrieve_kb("SAML SSO new users cannot authenticate group mapping", top_k=3)

    assert any(result["path"] == "troubleshooting/authentication-sso.md" for result in results)


def test_billing_query_retrieves_billing_document():
    results = retrieve_kb("invoice seat billing annual plan upgrade credit", top_k=3)

    assert any(result["path"] == "billing/billing-and-plans.md" for result in results)


def test_integration_error_query_retrieves_integration_troubleshooting_document():
    results = retrieve_kb("webhook not received Salesforce Snowflake integration error", top_k=3)

    assert any(result["path"] == "troubleshooting/performance-and-integrations.md" for result in results)


def test_results_are_ordered_deterministically():
    first = retrieve_kb("support SLA plan limits", top_k=5)
    second = retrieve_kb("support SLA plan limits", top_k=5)

    assert first == second
    assert [result["score"] for result in first] == sorted(
        [result["score"] for result in first],
        reverse=True,
    )


def test_top_k_is_respected():
    assert len(retrieve_kb("plan support SLA limits", top_k=2)) == 2
    assert retrieve_kb("plan support SLA limits", top_k=0) == []


def test_empty_query_is_handled_safely():
    assert retrieve_kb("") == []
    assert retrieve_kb("   ") == []


def test_query_with_no_useful_match_returns_empty_results():
    assert retrieve_kb("zzzxqv qqqnomatch") == []
