"""Persistence layer.

`repository` defines the storage contract the pipeline/API depend on, plus an
in-memory implementation used by tests and quick local runs. The Postgres-backed
implementation lives in `sql_repository` and is imported separately so that
importing the contract never drags in SQLAlchemy.
"""
from .repository import InMemoryRepository, ResearchRepository, SessionRecord

__all__ = ["ResearchRepository", "InMemoryRepository", "SessionRecord"]
