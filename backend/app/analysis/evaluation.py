"""Automated evaluation against the PRD §24 benchmarks.

PRD §24 defines internal benchmarks a good report should meet:

* at least 80% of major claims have explicit source support;
* at least 3 high-quality sources for substantial topics (when available);
* contradictions are flagged rather than hidden.

`evaluate_report` checks these deterministically from the report + sources and
returns a pass/fail per benchmark plus an overall verdict. Exposed via
GET /research/{id}/evaluation, and reused by the eval-harness test to score a
sample set.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..models.report import CITATION_RE, Report
from ..models.sources import MergedSource

_MIN_CLAIM_SUPPORT = 0.80
_MIN_HIGH_QUALITY_SOURCES = 3
_HIGH_QUALITY_THRESHOLD = 4


@dataclass
class BenchmarkResult:
    """The outcome of one benchmark check."""

    name: str
    passed: bool
    detail: str


@dataclass
class EvaluationResult:
    """The full evaluation: per-benchmark results and an overall verdict."""

    benchmarks: list[BenchmarkResult]
    passed: bool


def _claim_support_rate(report: Report, valid_ids: set[str]) -> float:
    """Fraction of sections (major claims) carrying at least one valid citation."""
    texts: list[str] = []
    for section in report.sections:
        parts = [section.body or ""]
        if section.list_items:
            parts.extend(section.list_items)
        if section.table:
            parts.extend(section.table.columns)
            for row in section.table.rows:
                parts.extend(row)
        texts.append(" ".join(parts))
    if not texts:
        return 0.0
    supported = sum(
        1 for t in texts if any(cid in valid_ids for cid in CITATION_RE.findall(t))
    )
    return supported / len(texts)


def evaluate_report(report: Report, sources: list[MergedSource]) -> EvaluationResult:
    """Score a report against the PRD §24 benchmarks."""
    valid_ids = {s.id for s in sources}
    benchmarks: list[BenchmarkResult] = []

    # 1. Claim support >= 80%.
    rate = _claim_support_rate(report, valid_ids)
    benchmarks.append(
        BenchmarkResult(
            name="claim_support",
            passed=rate >= _MIN_CLAIM_SUPPORT,
            detail=f"{rate:.0%} of sections have a valid citation (target ≥ 80%)",
        )
    )

    # 2. >= 3 high-quality sources, only enforced "when available" (>= 3 sources total).
    high_quality = sum(1 for s in sources if s.quality >= _HIGH_QUALITY_THRESHOLD)
    if len(sources) >= _MIN_HIGH_QUALITY_SOURCES:
        passed = high_quality >= _MIN_HIGH_QUALITY_SOURCES
        detail = f"{high_quality} high-quality sources (target ≥ 3)"
    else:
        passed = True  # not enough sources available to require it
        detail = f"only {len(sources)} sources available; benchmark not applicable"
    benchmarks.append(
        BenchmarkResult(name="high_quality_sources", passed=passed, detail=detail)
    )

    # 3. Contradictions / limitations flagged rather than hidden.
    has_limitations = len(report.risks_limitations) > 0
    benchmarks.append(
        BenchmarkResult(
            name="limitations_surfaced",
            passed=has_limitations,
            detail=(
                f"{len(report.risks_limitations)} risk/limitation item(s) surfaced"
                if has_limitations
                else "no risks or limitations surfaced"
            ),
        )
    )

    return EvaluationResult(
        benchmarks=benchmarks, passed=all(b.passed for b in benchmarks)
    )
