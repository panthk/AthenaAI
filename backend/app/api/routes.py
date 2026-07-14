"""Research API routes (Milestone 3 subset of PRD §26).

Implemented now:
    POST /research              create a run (async)
    GET  /research              list sessions
    GET  /research/{id}         session status + result (plan, report, sources)
    GET  /research/{id}/sources sources used
    POST /research/{id}/refine  revise an existing report (async)
    GET  /research/{id}/export  download the report as Markdown or PDF

Deferred to a later milestone: GET /research/{id}/stream (streaming progress).
"""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import Response

from ..analysis import compute_metrics, evaluate_report
from ..config import get_settings
from ..db.repository import ResearchRepository
from ..export import render_markdown, render_pdf
from ..logging_events import log_event
from ..orchestration.graph import build_default_deps, run_research
from ..orchestration.progress import get_progress_store
from ..orchestration.refine import run_refine
from .dependencies import get_repository
from .schemas import (
    BenchmarkOut,
    EvaluationResponse,
    MetricsResponse,
    ProgressEventOut,
    ProgressResponse,
    RefineRequest,
    ResearchCreatedResponse,
    ResearchRequest,
    SessionDetail,
    SessionSummary,
    SourcesResponse,
)

logger = logging.getLogger("athena.api")

router = APIRouter(prefix="/research", tags=["research"])


async def _run_pipeline(
    session_id: str, query: str, provider: str | None, repo: ResearchRepository
) -> None:
    """Background entrypoint: run the pipeline, swallowing errors after logging.

    Failures are already reflected in session status by the pipeline; we must
    not let an exception escape a background task.
    """
    try:
        await run_research(session_id, query, build_default_deps(repo, provider))
    except Exception:  # noqa: BLE001
        logger.exception("Background research task failed for %s", session_id)


async def _run_refine(
    session_id: str, instruction: str, provider: str | None, repo: ResearchRepository
) -> None:
    """Background entrypoint for a refine run."""
    try:
        await run_refine(session_id, instruction, build_default_deps(repo, provider))
    except Exception:  # noqa: BLE001
        logger.exception("Background refine task failed for %s", session_id)


@router.post("", response_model=ResearchCreatedResponse, status_code=202)
async def create_research(
    body: ResearchRequest,
    background: BackgroundTasks,
    repo: ResearchRepository = Depends(get_repository),
) -> ResearchCreatedResponse:
    """Accept a research question and process it asynchronously."""
    provider = body.provider or get_settings().llm_provider
    session_id = await repo.create_session(body.query, provider)
    get_progress_store().add(session_id, "queued", "Queued…")
    background.add_task(_run_pipeline, session_id, body.query, provider, repo)
    return ResearchCreatedResponse(id=session_id, status="pending")


@router.get("", response_model=list[SessionSummary])
async def list_research(
    repo: ResearchRepository = Depends(get_repository),
) -> list[SessionSummary]:
    """List research sessions, most recent first."""
    records = await repo.list_sessions()
    return [
        SessionSummary(
            id=r.id, query=r.query, status=r.status, created_at=r.created_at
        )
        for r in records
    ]


@router.get("/{session_id}", response_model=SessionDetail)
async def get_research(
    session_id: str,
    repo: ResearchRepository = Depends(get_repository),
) -> SessionDetail:
    """Return a session's status and (when ready) its result."""
    record = await repo.get_session(session_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research session not found")
    return SessionDetail(
        id=record.id,
        query=record.query,
        status=record.status,
        created_at=record.created_at,
        provider=record.provider,
        plan=record.plan,
        summary=record.summary,
        report=record.report,
        sources=record.sources,
    )


@router.get("/{session_id}/sources", response_model=SourcesResponse)
async def get_research_sources(
    session_id: str,
    repo: ResearchRepository = Depends(get_repository),
) -> SourcesResponse:
    """Return the merged sources for a session."""
    record = await repo.get_session(session_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research session not found")
    return SourcesResponse(id=record.id, sources=record.sources)


@router.get("/{session_id}/progress", response_model=ProgressResponse)
async def get_research_progress(
    session_id: str,
    repo: ResearchRepository = Depends(get_repository),
) -> ProgressResponse:
    """Return the live activity feed for a session (polled while running)."""
    record = await repo.get_session(session_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research session not found")
    events = get_progress_store().get(session_id)
    return ProgressResponse(
        id=session_id,
        status=record.status,
        events=[
            ProgressEventOut(
                seq=e.seq, phase=e.phase, message=e.message, created_at=e.created_at
            )
            for e in events
        ],
    )


@router.get("/{session_id}/metrics", response_model=MetricsResponse)
async def get_research_metrics(
    session_id: str,
    repo: ResearchRepository = Depends(get_repository),
) -> MetricsResponse:
    """Return analytics metrics for a completed session (PRD §23)."""
    record = await repo.get_session(session_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research session not found")
    if record.report is None:
        raise HTTPException(status_code=409, detail="Session has no report yet")
    m = compute_metrics(
        sources=record.sources,
        report=record.report,
        created_at=record.created_at,
        completed_at=record.completed_at,
        refine_count=record.refine_count,
    )
    return MetricsResponse(
        id=record.id,
        sources_retrieved=m.sources_retrieved,
        sources_used=m.sources_used,
        high_quality_sources=m.high_quality_sources,
        citation_coverage=m.citation_coverage,
        contradictions_flagged=m.contradictions_flagged,
        time_to_final_seconds=m.time_to_final_seconds,
        refine_count=m.refine_count,
    )


@router.get("/{session_id}/evaluation", response_model=EvaluationResponse)
async def get_research_evaluation(
    session_id: str,
    repo: ResearchRepository = Depends(get_repository),
) -> EvaluationResponse:
    """Score a completed session against the PRD §24 benchmarks."""
    record = await repo.get_session(session_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research session not found")
    if record.report is None:
        raise HTTPException(status_code=409, detail="Session has no report yet")
    result = evaluate_report(record.report, record.sources)
    return EvaluationResponse(
        id=record.id,
        passed=result.passed,
        benchmarks=[
            BenchmarkOut(name=b.name, passed=b.passed, detail=b.detail)
            for b in result.benchmarks
        ],
    )


@router.post(
    "/{session_id}/refine", response_model=ResearchCreatedResponse, status_code=202
)
async def refine_research(
    session_id: str,
    body: RefineRequest,
    background: BackgroundTasks,
    repo: ResearchRepository = Depends(get_repository),
) -> ResearchCreatedResponse:
    """Revise an existing report per a follow-up instruction (async)."""
    record = await repo.get_session(session_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research session not found")
    if record.report is None:
        # Can't refine before there's a report to refine.
        raise HTTPException(
            status_code=409, detail="Session has no report to refine yet"
        )
    provider = record.provider or get_settings().llm_provider
    get_progress_store().add(session_id, "refining", "Refining the report…")
    background.add_task(_run_refine, session_id, body.instruction, provider, repo)
    return ResearchCreatedResponse(id=session_id, status="refining")


@router.get("/{session_id}/export")
async def export_research(
    session_id: str,
    format: str = Query("markdown", pattern="^(markdown|pdf)$"),
    repo: ResearchRepository = Depends(get_repository),
) -> Response:
    """Download a completed report as Markdown or PDF (PRD §22)."""
    record = await repo.get_session(session_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research session not found")
    if record.report is None:
        raise HTTPException(status_code=409, detail="Session has no report to export yet")

    generated_at = datetime.now(timezone.utc)
    if format == "pdf":
        content: bytes = render_pdf(
            query=record.query,
            report=record.report,
            sources=record.sources,
            generated_at=generated_at,
        )
        media_type, ext = "application/pdf", "pdf"
    else:
        content = render_markdown(
            query=record.query,
            report=record.report,
            sources=record.sources,
            generated_at=generated_at,
        ).encode("utf-8")
        media_type, ext = "text/markdown", "md"

    # Persist the file and record the export (PRD §27 exports table).
    settings = get_settings()
    os.makedirs(settings.export_dir, exist_ok=True)
    filename = f"{session_id}.{ext}"
    file_path = os.path.join(settings.export_dir, filename)
    with open(file_path, "wb") as fh:
        fh.write(content)
    await repo.save_export(session_id, format, file_path)
    log_event(session_id, "export_completed", format=format)

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
