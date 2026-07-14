"""Per-session analytics metrics (PRD §23 "Metrics to Track").

Computes the quantitative metrics for one research session from its stored data:
sources retrieved/used, citation coverage, contradictions surfaced, high-quality
source count, time-to-final, and refine count. Exposed via GET /research/{id}/metrics.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..models.report import Report, referenced_source_ids
from ..models.sources import MergedSource

# A source is "high quality" at 4-5 (official docs, papers, repos, company blogs).
_HIGH_QUALITY_THRESHOLD = 4


@dataclass
class SessionMetrics:
    """Quantitative metrics for a completed research session."""

    sources_retrieved: int
    sources_used: int
    high_quality_sources: int
    citation_coverage: float  # fraction of sections with >=1 valid citation
    contradictions_flagged: int
    time_to_final_seconds: float | None
    refine_count: int


def _section_texts(report: Report) -> list[str]:
    """Concatenated text of each section (for per-section citation checks)."""
    texts: list[str] = []
    for section in report.sections:
        parts: list[str] = []
        if section.body:
            parts.append(section.body)
        if section.list_items:
            parts.extend(section.list_items)
        if section.table:
            parts.extend(section.table.columns)
            for row in section.table.rows:
                parts.extend(row)
        texts.append(" ".join(parts))
    return texts


def compute_metrics(
    *,
    sources: list[MergedSource],
    report: Report,
    created_at: datetime,
    completed_at: datetime | None,
    refine_count: int,
) -> SessionMetrics:
    """Compute the metrics for one session."""
    valid_ids = {s.id for s in sources}
    used_ids = referenced_source_ids(report) & valid_ids

    sections = _section_texts(report)
    from ..models.report import CITATION_RE

    cited_sections = sum(
        1 for text in sections if any(cid in valid_ids for cid in CITATION_RE.findall(text))
    )
    coverage = (cited_sections / len(sections)) if sections else 0.0

    contradictions = sum(
        1 for risk in report.risks_limitations if risk.lower().startswith("contradiction")
    )

    time_to_final = (
        (completed_at - created_at).total_seconds()
        if completed_at is not None
        else None
    )

    return SessionMetrics(
        sources_retrieved=len(sources),
        sources_used=len(used_ids),
        high_quality_sources=sum(1 for s in sources if s.quality >= _HIGH_QUALITY_THRESHOLD),
        citation_coverage=round(coverage, 3),
        contradictions_flagged=contradictions,
        time_to_final_seconds=time_to_final,
        refine_count=refine_count,
    )
