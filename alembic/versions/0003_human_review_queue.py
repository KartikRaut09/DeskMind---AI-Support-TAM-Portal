"""add human_review_queue table

Revision ID: 0003_human_review_queue
Revises: 0002_eval_runs
Create Date: 2026-12-24
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_human_review_queue"
down_revision = "0002_eval_runs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "human_review_queue",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("ticket_id", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_human_review_queue_ticket_id", "human_review_queue", ["ticket_id"])


def downgrade() -> None:
    op.drop_index("ix_human_review_queue_ticket_id", table_name="human_review_queue")
    op.drop_table("human_review_queue")
