"""Evaluation harness against PRD §24 benchmarks."""
from __future__ import annotations

from app.analysis.evaluation import evaluate_report
from app.models.enums import Confidence, SourceType
from app.models.report import Report, ReportSection, SectionType
from app.models.sources import MergedSource


def _sources(n_high: int = 3):
    sources = []
    for i in range(1, n_high + 1):
        sources.append(MergedSource(id=f"S{i}", title=f"T{i}", url=f"https://a/{i}",
                                    domain="a", source_type=SourceType.official_docs, quality=5))
    return sources


def _section(body: str) -> ReportSection:
    return ReportSection(heading="h", type=SectionType.text,
                         confidence=Confidence.high, body=body)


def test_passing_report():
    report = Report(
        title="t", executive_summary="e [S1]",
        sections=[_section("a [S1]"), _section("b [S2]")],
        risks_limitations=["a caveat"], next_steps=[],
    )
    result = evaluate_report(report, _sources())
    assert result.passed
    assert {b.name for b in result.benchmarks} == {
        "claim_support", "high_quality_sources", "limitations_surfaced"
    }


def test_fails_when_claims_uncited():
    report = Report(
        title="t", executive_summary="e",
        sections=[_section("uncited a"), _section("uncited b")],
        risks_limitations=["a caveat"], next_steps=[],
    )
    result = evaluate_report(report, _sources())
    assert not result.passed
    claim = next(b for b in result.benchmarks if b.name == "claim_support")
    assert not claim.passed


def test_fails_when_no_limitations():
    report = Report(
        title="t", executive_summary="e [S1]",
        sections=[_section("a [S1]")],
        risks_limitations=[], next_steps=[],
    )
    result = evaluate_report(report, _sources())
    assert not result.passed
    lim = next(b for b in result.benchmarks if b.name == "limitations_surfaced")
    assert not lim.passed


def test_high_quality_benchmark_not_applicable_with_few_sources():
    # Only 1 source available -> benchmark passes as "not applicable".
    report = Report(
        title="t", executive_summary="e [S1]", sections=[_section("a [S1]")],
        risks_limitations=["c"], next_steps=[],
    )
    result = evaluate_report(report, _sources(n_high=1))
    hq = next(b for b in result.benchmarks if b.name == "high_quality_sources")
    assert hq.passed
    assert "not applicable" in hq.detail
