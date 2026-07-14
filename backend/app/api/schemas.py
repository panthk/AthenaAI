"""Request/response schemas for the REST API.

These are the wire contracts; they wrap the internal domain models (Plan,
MergedSource, …) so the HTTP surface can evolve independently of storage.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from ..models.plan import Plan
from ..models.report import Report
from ..models.sources import MergedSource

# Providers a user may request. Anthropic is deliberately excluded ("coming
# soon"); an unlisted value is rejected with a 422 by Pydantic.
SelectableProvider = Literal["ollama", "gemini"]


class ResearchRequest(BaseModel):
    """Body for POST /research."""

    query: str = Field(min_length=1, description="The user's research question.")
    provider: SelectableProvider | None = Field(
        default=None, description="Which LLM to use; defaults to the server setting."
    )


class RefineRequest(BaseModel):
    """Body for POST /research/:id/refine."""

    instruction: str = Field(
        min_length=1, description="How to revise the existing report."
    )


class ResearchCreatedResponse(BaseModel):
    """Response for POST /research (and /refine) — accepted, processing async."""

    id: str
    status: str


class SessionSummary(BaseModel):
    """Compact session view for the list endpoint (GET /research)."""

    id: str
    query: str
    status: str
    created_at: datetime


class SessionDetail(BaseModel):
    """Full session view (GET /research/:id)."""

    id: str
    query: str
    status: str
    created_at: datetime
    provider: str | None = None
    plan: Plan | None = None
    summary: str | None = None
    report: Report | None = None
    sources: list[MergedSource] = Field(default_factory=list)


class SourcesResponse(BaseModel):
    """Response for GET /research/:id/sources."""

    id: str
    sources: list[MergedSource]


class ProgressEventOut(BaseModel):
    """One live progress event."""

    seq: int
    phase: str
    message: str
    created_at: datetime


class ProgressResponse(BaseModel):
    """Response for GET /research/:id/progress — the live activity feed."""

    id: str
    status: str
    events: list[ProgressEventOut]


class MetricsResponse(BaseModel):
    """Response for GET /research/:id/metrics (PRD §23 metrics)."""

    id: str
    sources_retrieved: int
    sources_used: int
    high_quality_sources: int
    citation_coverage: float
    contradictions_flagged: int
    time_to_final_seconds: float | None
    refine_count: int


class BenchmarkOut(BaseModel):
    """One benchmark result within an evaluation."""

    name: str
    passed: bool
    detail: str


class EvaluationResponse(BaseModel):
    """Response for GET /research/:id/evaluation (PRD §24 benchmarks)."""

    id: str
    passed: bool
    benchmarks: list[BenchmarkOut]
