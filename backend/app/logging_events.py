"""Structured event logging.

PRD §23 requires specific pipeline events to be logged; they feed the §24
evaluation metrics, so this is required instrumentation, not optional. Milestone
1 emits the subset that the basic pipeline produces:

    query_submitted, plan_created, search_executed, source_retrieved,
    report_generated

Later milestones add: summary_created, critique_generated, export_completed.
"""
from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger("athena.events")

# The canonical event vocabulary (PRD §23). Kept as a set so a typo in a call
# site is caught in tests rather than silently emitting an unknown event.
KNOWN_EVENTS: frozenset[str] = frozenset(
    {
        "query_submitted",
        "plan_created",
        "search_executed",
        "source_retrieved",
        "summary_created",
        "critique_generated",
        "report_generated",
        "export_completed",
    }
)


def log_event(session_id: str | None, event: str, **fields: Any) -> None:
    """Emit one structured pipeline event as a single JSON log line."""
    if event not in KNOWN_EVENTS:
        raise ValueError(f"Unknown event '{event}'. Add it to KNOWN_EVENTS first.")
    payload = {"event": event, "session_id": session_id, **fields}
    logger.info(json.dumps(payload, default=str))
