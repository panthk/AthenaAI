"""FastAPI dependency wiring.

The repository is provided through a single override point so tests can swap in
the in-memory implementation without touching route code.
"""
from __future__ import annotations

from ..db.repository import ResearchRepository
from ..db.sql_repository import SqlResearchRepository

# Module-level singleton so the same repository instance serves requests and the
# background pipeline tasks they spawn. Tests replace this via
# `app.dependency_overrides` / `set_repository`.
_repository: ResearchRepository | None = None


def set_repository(repo: ResearchRepository | None) -> None:
    """Install (or clear) the process-wide repository."""
    global _repository
    _repository = repo


def get_repository() -> ResearchRepository:
    """Return the active repository, defaulting to the Postgres implementation."""
    global _repository
    if _repository is None:
        _repository = SqlResearchRepository()
    return _repository
