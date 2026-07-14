"""Refine runner — drives the optional 5th stage on demand.

Unlike the main pipeline, refine is a single-stage, user-triggered operation, so
it runs as a focused async routine rather than a LangGraph graph. It loads the
session's existing report + canonical sources, reworks them per the instruction,
and stores the revised report in place (PRD §13.2 follow-up flow).
"""
from __future__ import annotations

import logging

from ..agents.refine import refine_report
from ..agents.report import ReportValidationError
from ..logging_events import log_event
from .graph import PipelineDeps

logger = logging.getLogger("athena.refine")


async def run_refine(session_id: str, instruction: str, deps: PipelineDeps) -> None:
    """Refine an existing session's report with a follow-up instruction.

    Requires the session to already have a report and sources. Marks the session
    `refining` while it works, then `completed` (or an explicit failure status).
    """
    record = await deps.repo.get_session(session_id)
    if record is None or record.report is None:
        # Nothing to refine — caller (the API route) should have prevented this.
        logger.warning("run_refine called on session %s with no report", session_id)
        return

    await deps.repo.increment_refine_count(session_id)
    await deps.repo.update_status(session_id, "refining")
    try:
        revised = await refine_report(
            record.report,
            record.sources,
            instruction,
            llm=deps.llm,
            max_validation_retries=deps.settings.report_max_validation_retries,
        )
    except ReportValidationError:
        logger.warning("Refine validation failed for %s", session_id)
        await deps.repo.update_status(session_id, "failed_report")
        raise

    await deps.repo.save_report(session_id, revised)
    log_event(session_id, "report_generated", sections=len(revised.sections), refined=True)
    deps.progress.add(
        session_id, "completed", f"Refined report ready — {len(revised.sections)} sections"
    )
    await deps.repo.update_status(session_id, "completed")
