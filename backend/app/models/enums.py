"""Enumerations and the deterministic source-quality mapping.

Confidence is ALWAYS one of exactly High/Medium/Low as a typed enum, never a
free string (CLAUDE.md "Product invariants"). Source `quality` (1-5) is derived
deterministically from `source_type` here — it is never left to the LLM to
self-assign (CLAUDE.md "Data contracts", PRD §11.5).
"""
from __future__ import annotations

from enum import Enum


class OutputMode(str, Enum):
    """How the final answer should be shaped (Plan.output_mode)."""

    brief = "brief"
    standard = "standard"
    deep = "deep"
    comparison = "comparison"


class Confidence(str, Enum):
    """Typed confidence label for a claim/finding."""

    high = "High"
    medium = "Medium"
    low = "Low"


class SourceType(str, Enum):
    """Source categories, ordered by the PRD §11.5 preference ranking."""

    official_docs = "official_docs"
    academic_paper = "academic_paper"
    source_repo = "source_repo"
    company_blog = "company_blog"
    news = "news"
    secondary_blog = "secondary_blog"
    forum = "forum"
    web = "web"  # generic / unclassified fallback


# Deterministic quality (1-5) per source type. Official docs / academic papers
# are the strongest evidence (5); forums the weakest (1). Anything unrecognized
# falls back to a neutral-low 2 via `quality_for`.
QUALITY_BY_SOURCE_TYPE: dict[SourceType, int] = {
    SourceType.official_docs: 5,
    SourceType.academic_paper: 5,
    SourceType.source_repo: 4,
    SourceType.company_blog: 4,
    SourceType.news: 3,
    SourceType.secondary_blog: 2,
    SourceType.web: 2,
    SourceType.forum: 1,
}


def quality_for(source_type: SourceType) -> int:
    """Return the deterministic 1-5 quality score for a source type."""
    return QUALITY_BY_SOURCE_TYPE.get(source_type, 2)
