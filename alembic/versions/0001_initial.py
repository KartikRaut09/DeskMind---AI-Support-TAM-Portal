"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-24
"""

import sqlalchemy as sa
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tickets",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("ticket_id", sa.String(length=64), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tickets_ticket_id", "tickets", ["ticket_id"])

    op.create_table(
        "triage_results",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("ticket_pk", sa.Integer(), sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("ticket_id", sa.String(length=64), nullable=False),
        sa.Column("product", sa.String(length=128), nullable=False),
        sa.Column("product_area", sa.String(length=128), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("urgency", sa.String(length=8), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("known_issue", sa.Boolean(), nullable=False),
        sa.Column("kb_matched", sa.Boolean(), nullable=False),
        sa.Column("kb_path", sa.String(length=256), nullable=True),
        sa.Column("kb_section", sa.String(length=256), nullable=True),
        sa.Column("kb_score", sa.Float(), nullable=True),
        sa.Column("recommended_team", sa.String(length=128), nullable=False),
        sa.Column("first_response", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_triage_results_ticket_pk", "triage_results", ["ticket_pk"])
    op.create_index("ix_triage_results_ticket_id", "triage_results", ["ticket_id"])

    op.create_table(
        "account_briefs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("account_id", sa.String(length=64), nullable=False),
        sa.Column("executive_summary", sa.Text(), nullable=False),
        sa.Column("risks", sa.JSON(), nullable=False),
        sa.Column("talking_points", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_account_briefs_account_id", "account_briefs", ["account_id"])


def downgrade() -> None:
    op.drop_index("ix_account_briefs_account_id", table_name="account_briefs")
    op.drop_table("account_briefs")
    op.drop_index("ix_triage_results_ticket_id", table_name="triage_results")
    op.drop_index("ix_triage_results_ticket_pk", table_name="triage_results")
    op.drop_table("triage_results")
    op.drop_index("ix_tickets_ticket_id", table_name="tickets")
    op.drop_table("tickets")
