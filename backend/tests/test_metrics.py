"""Per-session metrics (PRD §23)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.analysis.metrics import compute_metrics
from app.models.enums import Confidence, SourceType
from app.models.report import Report, ReportSection, SectionType
from app.models.sources import MergedSource

_START = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)


def _sources():
    return [
        MergedSource(id="S1", title="A", url="https://a/1", domain="a",
                     source_type=SourceType.official_docs, quality=5),
        MergedSource(id="S2", title="B", url="https://b/2", domain="b",
                     source_type=SourceType.forum, quality=1),
    ]


def _report():
    return Report(
        title="t",
        executive_summary="Summary [S1].",
        sections=[
            ReportSection(heading="A", type=SectionType.text,
                          confidence=Confidence.high, body="Cited point [S1]."),
            ReportSection(heading="B", type=SectionType.text,
                          confidence=Confidence.low, body="Uncited point."),
        ],
        risks_limitations=['Contradiction: "x" conflicts with "y"'],
        next_steps=[],
    )


def test_compute_metrics():
    m = compute_metrics(
        sources=_sources(),
        report=_report(),
        created_at=_START,
        completed_at=_START + timedelta(seconds=90),
        refine_count=1,
    )
    assert m.sources_retrieved == 2
    assert m.sources_used == 1  # only S1 is cited
    assert m.high_quality_sources == 1  # S1 quality 5
    assert m.citation_coverage == 0.5  # 1 of 2 sections cited
    assert m.contradictions_flagged == 1
    assert m.time_to_final_seconds == 90.0
    assert m.refine_count == 1


def test_time_to_final_none_when_incomplete():
    m = compute_metrics(
        sources=_sources(), report=_report(),
        created_at=_START, completed_at=None, refine_count=0,
    )
    assert m.time_to_final_seconds is None
