"""add provider column to research_sessions (LLM provider selector)

Revision ID: 0004
Revises: 0003
Create Date: 2026-07-11
"""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "research_sessions",
        sa.Column("provider", sa.String(length=16), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("research_sessions", "provider")
