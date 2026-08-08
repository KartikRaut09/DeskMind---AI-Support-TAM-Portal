import json
from datetime import datetime, timezone
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
KNOWLEDGE_BASE_DIR = ROOT_DIR / "knowledge-base"


def _load_json(path):
    with Path(path).open(encoding="utf-8") as file:
        return json.load(file)


def load_tickets(path=None):
    return _load_json(path or DATA_DIR / "tickets.json")


def load_accounts(path=None):
    return _load_json(path or DATA_DIR / "accounts.json")


def load_knowledge_base(directory=None):
    base_dir = Path(directory or KNOWLEDGE_BASE_DIR)
    documents = []

    for path in sorted(base_dir.rglob("*.md")):
        relative_path = path.relative_to(base_dir).as_posix()
        documents.append(
            {
                "filename": path.name,
                "path": relative_path,
                "content": path.read_text(encoding="utf-8"),
            }
        )

    return documents


def get_account(account_id, accounts=None):
    account_records = accounts if accounts is not None else load_accounts()
    return next((account for account in account_records if account["account_id"] == account_id), None)


def get_tickets_for_account(account_id, tickets=None):
    ticket_records = tickets if tickets is not None else load_tickets()
    return [ticket for ticket in ticket_records if ticket["account_id"] == account_id]


def parse_ticket_timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def filter_tickets_by_created_at(tickets, start=None, end=None):
    filtered = []

    for ticket in tickets:
        created_at = parse_ticket_timestamp(ticket["created_at"])
        if start is not None and created_at < start:
            continue
        if end is not None and created_at > end:
            continue
        filtered.append(ticket)

    return filtered
