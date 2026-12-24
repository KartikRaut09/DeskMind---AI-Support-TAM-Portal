"""add eval_runs table

Revision ID: 0002_eval_runs
Revises: 0001_initial
Create Date: 2026-12-24
"""

import sqlalchemy as sa
from alembic import op

revision = "0002_eval_runs"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "eval_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("mode", sa.String(length=64), nullable=False),
        sa.Column("runs", sa.Integer(), nullable=False),
        sa.Column("mean_score", sa.Float(), nullable=False),
        sa.Column("std_score", sa.Float(), nullable=False),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_eval_runs_mode", "eval_runs", ["mode"])


def downgrade() -> None:
    op.drop_index("ix_eval_runs_mode", table_name="eval_runs")
    op.drop_table("eval_runs")
