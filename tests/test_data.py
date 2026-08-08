from datetime import timezone

from app.data import (
    get_account,
    get_tickets_for_account,
    load_accounts,
    load_knowledge_base,
    load_tickets,
    parse_ticket_timestamp,
)


def test_loads_all_tickets():
    assert len(load_tickets()) == 500


def test_loads_all_accounts():
    assert len(load_accounts()) == 50


def test_loads_knowledge_base_documents():
    documents = load_knowledge_base()

    assert len(documents) == 9
    assert all(document["path"].endswith(".md") for document in documents)
    assert all(document["filename"] for document in documents)
    assert all(document["content"] for document in documents)


def test_known_account_can_be_retrieved():
    account = get_account("ACC-3336")

    assert account is not None
    assert account["company"] == "Omni Consumer Products"


def test_unknown_account_returns_none():
    assert get_account("ACC-0000") is None


def test_account_with_no_matching_tickets_returns_empty_list():
    assert get_tickets_for_account("ACC-3033") == []


def test_ticket_lookup_does_not_fabricate_missing_account_relationships():
    tickets = get_tickets_for_account("ACC-2535")

    assert len(tickets) == 1
    assert tickets[0]["ticket_id"] == "TKT-10000"
    assert get_account("ACC-2535") is None


def test_parse_ticket_timestamp_format():
    timestamp = parse_ticket_timestamp("2026-02-24T15:37:32.185501Z")

    assert timestamp.year == 2026
    assert timestamp.tzinfo == timezone.utc
