"""NetworkX knowledge graph linking Accounts, Tickets, Products, KBSections, and Teams."""

import networkx as nx

from app.data import load_accounts, load_tickets
from app.retrieval import chunk_knowledge_base
from app.routing import route_ticket


def _product_slug(product: str) -> str:
    return product.lower().replace(" ", "")


def build_knowledge_graph(accounts=None, tickets=None, chunks=None) -> nx.MultiDiGraph:
    graph = nx.MultiDiGraph()
    account_records = accounts if accounts is not None else load_accounts()
    ticket_records = tickets if tickets is not None else load_tickets()
    kb_chunks = chunks if chunks is not None else chunk_knowledge_base()

    for account in account_records:
        acc_id = f"account:{account['account_id']}"
        graph.add_node(acc_id, node_type="Account", account_id=account["account_id"], company=account.get("company"))

    product_names = {t["product"] for t in ticket_records if t.get("product")}
    for product in sorted(product_names):
        graph.add_node(f"product:{product}", node_type="Product", name=product)

    for chunk in kb_chunks:
        sec_id = f"kb:{chunk['path']}::{chunk['section']}"
        graph.add_node(sec_id, node_type="KBSection", path=chunk["path"], section=chunk["section"])
        path_lower = chunk["path"].lower().replace("-", "")
        for product in product_names:
            if _product_slug(product) in path_lower:
                graph.add_edge(f"product:{product}", sec_id, relation="DOCUMENTED_IN")

    for ticket in ticket_records:
        tkt_id = f"ticket:{ticket['ticket_id']}"
        graph.add_node(tkt_id, node_type="Ticket", ticket_id=ticket["ticket_id"], urgency=ticket.get("urgency"))
        if ticket.get("account_id"):
            acc_id = f"account:{ticket['account_id']}"
            if acc_id not in graph:
                graph.add_node(acc_id, node_type="Account", account_id=ticket["account_id"])
            graph.add_edge(acc_id, tkt_id, relation="FILED")
        if ticket.get("product"):
            graph.add_edge(tkt_id, f"product:{ticket['product']}", relation="ABOUT")
        team = route_ticket(
            product=ticket.get("product"),
            category=ticket.get("category"),
            product_area=ticket.get("product_area"),
            urgency=ticket.get("urgency"),
        )
        team_id = f"team:{team}"
        if team_id not in graph:
            graph.add_node(team_id, node_type="Team", name=team)
        graph.add_edge(tkt_id, team_id, relation="ROUTED_TO")

    return graph


def accounts_affected_by_product(product: str, graph: nx.MultiDiGraph | None = None) -> list[str]:
    kg = graph if graph is not None else build_knowledge_graph()
    prod_node = f"product:{product}"
    if prod_node not in kg:
        return []
    affected: set[str] = set()
    for ticket_node, _, edge_data in kg.in_edges(prod_node, data=True):
        if edge_data.get("relation") != "ABOUT":
            continue
        for acc_node, _, acc_edge in kg.in_edges(ticket_node, data=True):
            if acc_edge.get("relation") == "FILED":
                affected.add(kg.nodes[acc_node]["account_id"])
    return sorted(affected)


def kb_sections_for_product(product: str, graph: nx.MultiDiGraph | None = None) -> list[dict]:
    kg = graph if graph is not None else build_knowledge_graph()
    prod_node = f"product:{product}"
    if prod_node not in kg:
        return []
    sections = []
    for _, sec_node, edge_data in kg.out_edges(prod_node, data=True):
        if edge_data.get("relation") == "DOCUMENTED_IN":
            data = kg.nodes[sec_node]
            sections.append({"path": data["path"], "section": data["section"]})
    return sorted(sections, key=lambda item: (item["path"], item["section"]))
