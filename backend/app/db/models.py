"""SQLAlchemy ORM models — PRD §27 schema (Milestone 3 subset).

Persists sessions, their plans, sources, the final structured report, and
(Milestone 3) a record of each generated export. The `claims` and `users` tables
from §27 arrive with later milestones (claim-level storage and auth). `JSON` is
used for structured blobs so the ORM stays portable; on Postgres it maps to a
JSON column.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ResearchSession(Base):
    """A single research run (research_sessions)."""

    __tablename__ = "research_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    # The LLM provider chosen for this session ("ollama" | "gemini" | ...).
    provider: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # A short text preview (the report's executive summary) for list views.
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    # The full structured Report contract, serialized (final_report in PRD §27).
    final_report: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    # Set when the run reaches "completed" — powers time-to-final (PRD §23).
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Number of refine passes — powers the refinement-rate metric (PRD §23).
    refine_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    plan: Mapped["ResearchPlan | None"] = relationship(
        back_populates="session", uselist=False, cascade="all, delete-orphan"
    )
    sources: Mapped[list["Source"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class ResearchPlan(Base):
    """The stored plan for a session (research_plans)."""

    __tablename__ = "research_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("research_sessions.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    # The full Plan contract, serialized (plan_json in PRD §27).
    plan_json: Mapped[dict] = mapped_column(JSON, nullable=False)

    session: Mapped[ResearchSession] = relationship(back_populates="plan")


class Source(Base):
    """A merged source used by a session (sources)."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("research_sessions.id", ondelete="CASCADE"), nullable=False
    )
    # Stable "S1"/"S2" id within the session (distinct from the DB primary key).
    source_ref: Mapped[str] = mapped_column(String(16), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    published_date: Mapped[str | None] = mapped_column(String(64), nullable=True)
    snippet: Mapped[str] = mapped_column(Text, nullable=False, default="")
    quality: Mapped[int] = mapped_column(Integer, nullable=False)

    session: Mapped[ResearchSession] = relationship(back_populates="sources")


class Export(Base):
    """A record of one generated export file (exports, PRD §27)."""

    __tablename__ = "exports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("research_sessions.id", ondelete="CASCADE"), nullable=False
    )
    format: Mapped[str] = mapped_column(String(16), nullable=False)  # "markdown" | "pdf"
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
