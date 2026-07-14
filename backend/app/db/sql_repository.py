"""Postgres-backed `ResearchRepository` implementation.

Each method opens its own short transaction via the session factory, so it is
safe to call from request handlers and from background pipeline tasks alike.
"""
from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from ..models.enums import SourceType
from ..models.plan import Plan
from ..models.report import Report
from ..models.sources import MergedSource
from .models import Export, ResearchPlan, ResearchSession, Source
from .repository import SessionRecord
from .session import get_sessionmaker


class SqlResearchRepository:
    """Implements the `ResearchRepository` Protocol against Postgres."""

    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession] | None = None) -> None:
        self._sessionmaker = sessionmaker or get_sessionmaker()

    async def create_session(self, query: str, provider: str | None = None) -> str:
        import uuid

        session_id = str(uuid.uuid4())
        async with self._sessionmaker() as db:
            db.add(
                ResearchSession(
                    id=session_id, query=query, status="pending", provider=provider
                )
            )
            await db.commit()
        return session_id

    async def get_session(self, session_id: str) -> SessionRecord | None:
        async with self._sessionmaker() as db:
            row = await db.get(ResearchSession, session_id)
            if row is None:
                return None
            plan_row = (
                await db.execute(
                    select(ResearchPlan).where(ResearchPlan.session_id == session_id)
                )
            ).scalar_one_or_none()
            source_rows = (
                await db.execute(
                    select(Source).where(Source.session_id == session_id).order_by(Source.id)
                )
            ).scalars().all()
            return self._to_record(row, plan_row, source_rows)

    async def list_sessions(self) -> list[SessionRecord]:
        async with self._sessionmaker() as db:
            rows = (
                await db.execute(
                    select(ResearchSession).order_by(ResearchSession.created_at.desc())
                )
            ).scalars().all()
            return [self._to_record(row, None, []) for row in rows]

    async def update_status(self, session_id: str, status: str) -> None:
        from datetime import datetime, timezone

        async with self._sessionmaker() as db:
            row = await db.get(ResearchSession, session_id)
            if row is not None:
                row.status = status
                if status == "completed":
                    row.completed_at = datetime.now(timezone.utc)
                await db.commit()

    async def increment_refine_count(self, session_id: str) -> None:
        async with self._sessionmaker() as db:
            row = await db.get(ResearchSession, session_id)
            if row is not None:
                row.refine_count = (row.refine_count or 0) + 1
                await db.commit()

    async def save_plan(self, session_id: str, plan: Plan) -> None:
        async with self._sessionmaker() as db:
            await db.execute(
                delete(ResearchPlan).where(ResearchPlan.session_id == session_id)
            )
            db.add(ResearchPlan(session_id=session_id, plan_json=plan.model_dump(mode="json")))
            await db.commit()

    async def save_sources(self, session_id: str, sources: list[MergedSource]) -> None:
        async with self._sessionmaker() as db:
            await db.execute(delete(Source).where(Source.session_id == session_id))
            for src in sources:
                db.add(
                    Source(
                        session_id=session_id,
                        source_ref=src.id,
                        url=src.url,
                        title=src.title,
                        domain=src.domain,
                        source_type=src.source_type.value,
                        published_date=src.published_date,
                        snippet=src.snippet,
                        quality=src.quality,
                    )
                )
            await db.commit()

    async def save_report(self, session_id: str, report: Report) -> None:
        async with self._sessionmaker() as db:
            row = await db.get(ResearchSession, session_id)
            if row is not None:
                row.final_report = report.model_dump(mode="json")
                # The executive summary doubles as the list-view preview.
                row.summary = report.executive_summary
                await db.commit()

    async def save_export(self, session_id: str, fmt: str, file_path: str) -> None:
        async with self._sessionmaker() as db:
            db.add(Export(session_id=session_id, format=fmt, file_path=file_path))
            await db.commit()

    @staticmethod
    def _to_record(
        row: ResearchSession,
        plan_row: ResearchPlan | None,
        source_rows: list[Source],
    ) -> SessionRecord:
        return SessionRecord(
            id=row.id,
            query=row.query,
            status=row.status,
            created_at=row.created_at,
            completed_at=row.completed_at,
            refine_count=row.refine_count or 0,
            provider=row.provider,
            plan=Plan.model_validate(plan_row.plan_json) if plan_row else None,
            summary=row.summary,
            report=Report.model_validate(row.final_report) if row.final_report else None,
            sources=[
                MergedSource(
                    id=s.source_ref,
                    title=s.title,
                    url=s.url,
                    domain=s.domain,
                    source_type=SourceType(s.source_type),
                    published_date=s.published_date,
                    snippet=s.snippet,
                    quality=s.quality,
                )
                for s in source_rows
            ],
        )
