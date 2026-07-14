"""In-memory progress feed for live pipeline updates.

The research pipeline runs asynchronously in a background task; this store lets
the pipeline record granular, human-readable progress events as work happens
(e.g. "Researched: <subquestion> (5 sources)") and lets the API surface them so
the frontend can show a real-time activity feed.

It is process-global and in-memory on purpose: progress is ephemeral (it only
matters while a run is in flight), so it needs no database table or migration.
The trade-off is that it does not survive a restart and assumes a single worker
process — the same constraint the background-task pipeline already has.
"""
from __future__ import annotations

import itertools
from datetime import datetime, timezone

from pydantic import BaseModel


class ProgressEvent(BaseModel):
    """One human-readable progress update for a session."""

    seq: int
    phase: str
    message: str
    created_at: datetime


class ProgressStore:
    """Append-only, per-session list of progress events."""

    def __init__(self) -> None:
        self._events: dict[str, list[ProgressEvent]] = {}
        self._counter = itertools.count(1)

    def add(self, session_id: str, phase: str, message: str) -> None:
        """Record a progress event (called from pipeline nodes)."""
        event = ProgressEvent(
            seq=next(self._counter),
            phase=phase,
            message=message,
            created_at=datetime.now(timezone.utc),
        )
        self._events.setdefault(session_id, []).append(event)

    def get(self, session_id: str) -> list[ProgressEvent]:
        """Return all events recorded for a session, in order."""
        return list(self._events.get(session_id, []))

    def clear(self, session_id: str) -> None:
        self._events.pop(session_id, None)


_store = ProgressStore()


def get_progress_store() -> ProgressStore:
    """Return the process-wide progress store."""
    return _store
