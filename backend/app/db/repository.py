"""Storage contract + in-memory implementation.

The pipeline and API depend only on the `ResearchRepository` Protocol, so the
real Postgres store and the in-memory test double are fully interchangeable.
This module intentionally imports NO SQLAlchemy, keeping unit tests light.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Protocol

from ..models.plan import Plan
from ..models.report import Report
from ..models.sources import MergedSource


@dataclass
class SessionRecord:
    """The stored view of a research session (mirrors research_sessions)."""

    id: str
    query: str
    status: str
    created_at: datetime
    plan: Plan | None = None
    sources: list[MergedSource] = field(default_factory=list)
    summary: str | None = None
    report: Report | None = None
    provider: str | None = None  # the LLM provider chosen for this session
    completed_at: datetime | None = None
    refine_count: int = 0


class ResearchRepository(Protocol):
    """Everything the pipeline + refine flow need to persist and read back."""

    async def create_session(self, query: str, provider: str | None = None) -> str: ...
    async def get_session(self, session_id: str) -> SessionRecord | None: ...
    async def list_sessions(self) -> list[SessionRecord]: ...
    async def update_status(self, session_id: str, status: str) -> None: ...
    async def save_plan(self, session_id: str, plan: Plan) -> None: ...
    async def save_sources(self, session_id: str, sources: list[MergedSource]) -> None: ...
    async def save_report(self, session_id: str, report: Report) -> None: ...
    async def save_export(self, session_id: str, fmt: str, file_path: str) -> None: ...
    async def increment_refine_count(self, session_id: str) -> None: ...


class InMemoryRepository:
    """Dict-backed repository for tests and no-database local runs."""

    def __init__(self) -> None:
        self._sessions: dict[str, SessionRecord] = {}
        # (session_id, format, file_path) tuples, in insertion order.
        self.exports: list[tuple[str, str, str]] = []

    async def create_session(self, query: str, provider: str | None = None) -> str:
        session_id = str(uuid.uuid4())
        self._sessions[session_id] = SessionRecord(
            id=session_id,
            query=query,
            status="pending",
            created_at=datetime.now(timezone.utc),
            provider=provider,
        )
        return session_id

    async def get_session(self, session_id: str) -> SessionRecord | None:
        return self._sessions.get(session_id)

    async def list_sessions(self) -> list[SessionRecord]:
        return sorted(
            self._sessions.values(), key=lambda s: s.created_at, reverse=True
        )

    async def update_status(self, session_id: str, status: str) -> None:
        record = self._sessions.get(session_id)
        if record is not None:
            record.status = status
            if status == "completed":
                record.completed_at = datetime.now(timezone.utc)

    async def increment_refine_count(self, session_id: str) -> None:
        record = self._sessions.get(session_id)
        if record is not None:
            record.refine_count += 1

    async def save_plan(self, session_id: str, plan: Plan) -> None:
        record = self._sessions.get(session_id)
        if record is not None:
            record.plan = plan

    async def save_sources(self, session_id: str, sources: list[MergedSource]) -> None:
        record = self._sessions.get(session_id)
        if record is not None:
            record.sources = list(sources)

    async def save_report(self, session_id: str, report: Report) -> None:
        record = self._sessions.get(session_id)
        if record is not None:
            record.report = report
            # The executive summary doubles as the list-view preview.
            record.summary = report.executive_summary

    async def save_export(self, session_id: str, fmt: str, file_path: str) -> None:
        self.exports.append((session_id, fmt, file_path))
