"""Principled confidence scoring (PRD §18)."""
from __future__ import annotations

from app.analysis.confidence import recalculate_confidences, score_confidence
from app.models.enums import Confidence, SourceType
from app.models.research import Finding, SourceItem, SubquestionResearch

_NOW = 2026


def test_high_quality_recent_direct_scores_high():
    c = score_confidence(
        source_qualities=[5],
        num_supporting=2,
        published_dates=["2025-06-01"],
        directness=Confidence.high,
        now_year=_NOW,
    )
    assert c is Confidence.high


def test_no_sources_scores_low_regardless_of_directness():
    c = score_confidence(
        source_qualities=[],
        num_supporting=0,
        published_dates=[],
        directness=Confidence.high,  # model claimed high, but there's no evidence
        now_year=_NOW,
    )
    assert c is Confidence.low


def test_weak_forum_old_indirect_scores_low():
    c = score_confidence(
        source_qualities=[1],
        num_supporting=1,
        published_dates=["2015"],
        directness=Confidence.low,
        now_year=_NOW,
    )
    assert c is Confidence.low


def test_recalculate_uses_cited_sources():
    research = SubquestionResearch(
        subquestion="q",
        findings=[
            Finding(claim="well supported", confidence=Confidence.low,
                    source_urls=["https://a.com/1"]),
            Finding(claim="unsupported", confidence=Confidence.high, source_urls=[]),
        ],
        sources=[
            SourceItem(title="Doc", url="https://a.com/1",
                       source_type=SourceType.official_docs, published_date="2025"),
        ],
    )
    recalculate_confidences(research, now_year=_NOW)
    # The first claim cites a quality-5 recent source -> upgraded off Low to Medium
    # (a single source only earns partial agreement credit).
    assert research.findings[0].confidence is Confidence.medium
    # The second cites nothing -> forced to Low despite the model saying High.
    assert research.findings[1].confidence is Confidence.low
