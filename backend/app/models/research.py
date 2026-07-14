"""Per-subquestion research contract — output of the Researcher agent.

Shape (CLAUDE.md "Data contracts"):
    { subquestion,
      findings: [{claim, confidence, source_urls[]}],
      sources:  [{title, url, domain, source_type, published_date, snippet}] }
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from .enums import Confidence, SourceType


class Finding(BaseModel):
    """A single claim extracted for a subquestion, with its confidence."""

    claim: str
    confidence: Confidence
    source_urls: list[str] = Field(default_factory=list)


class SourceItem(BaseModel):
    """A source encountered while researching one subquestion.

    `source_type` is assigned by the researcher; the deterministic `quality`
    score is derived from it later during merge — not stored here.
    """

    title: str
    url: str
    domain: str = ""
    source_type: SourceType = SourceType.web
    published_date: str | None = None
    snippet: str = ""


class SubquestionResearch(BaseModel):
    """Findings + sources for one subquestion."""

    subquestion: str
    findings: list[Finding] = Field(default_factory=list)
    sources: list[SourceItem] = Field(default_factory=list)
