"""add completed_at + refine_count to research_sessions (metrics)

Revision ID: 0005
Revises: 0004
Create Date: 2026-07-11
"""
from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "research_sessions",
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "research_sessions",
        sa.Column("refine_count", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("research_sessions", "refine_count")
    op.drop_column("research_sessions", "completed_at")
