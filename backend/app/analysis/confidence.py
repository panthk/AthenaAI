"""Principled confidence scoring (PRD §18).

PRD §18 requires a claim's confidence to be based on **source quality, source
agreement, recency, and directness of support** — not the model's unaided guess.
This module derives the High/Medium/Low label deterministically from those four
signals, using the LLM's own confidence only as the "directness" input (that's
the one signal that genuinely requires reading the source).

Applied in the researcher stage: after the LLM returns findings, each finding's
confidence is recomputed from the sources it actually cites.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

from ..models.enums import Confidence, SourceType, quality_for
from ..models.research import SubquestionResearch

# Signal weights (sum to 1.0).
_W_QUALITY = 0.35
_W_AGREEMENT = 0.25
_W_DIRECTNESS = 0.25
_W_RECENCY = 0.15

_DIRECTNESS = {Confidence.high: 1.0, Confidence.medium: 0.6, Confidence.low: 0.3}
_YEAR_RE = re.compile(r"(19|20)\d{2}")


def _recency_signal(published_dates: list[str | None], now_year: int) -> float:
    """0-1 recency score from the most recent parseable year; 0.3 when unknown."""
    years: list[int] = []
    for date in published_dates:
        if not date:
            continue
        match = _YEAR_RE.search(date)
        if match:
            years.append(int(match.group()))
    if not years:
        return 0.3
    age = max(0, now_year - max(years))
    if age <= 1:
        return 1.0
    if age <= 3:
        return 0.7
    if age <= 6:
        return 0.4
    return 0.3


def score_confidence(
    *,
    source_qualities: list[int],
    num_supporting: int,
    published_dates: list[str | None],
    directness: Confidence,
    now_year: int | None = None,
) -> Confidence:
    """Derive a confidence label from the four PRD §18 signals.

    A claim with no supporting sources scores Low regardless of the model's
    stated directness — no evidence, no confidence.
    """
    now_year = now_year or datetime.now(timezone.utc).year

    quality_signal = (max(source_qualities) / 5.0) if source_qualities else 0.0
    agreement_signal = min(num_supporting, 3) / 3.0
    recency = _recency_signal(published_dates, now_year)
    directness_signal = _DIRECTNESS[directness]

    score = (
        _W_QUALITY * quality_signal
        + _W_AGREEMENT * agreement_signal
        + _W_DIRECTNESS * directness_signal
        + _W_RECENCY * recency
    )
    if source_qualities and score >= 0.70:
        return Confidence.high
    if score >= 0.45:
        return Confidence.medium
    return Confidence.low


def recalculate_confidences(
    research: SubquestionResearch, now_year: int | None = None
) -> SubquestionResearch:
    """Return a copy of `research` with each finding's confidence recomputed
    from the sources it cites."""
    # Map each source URL to (quality, published_date) for lookup.
    by_url: dict[str, tuple[int, str | None]] = {}
    for src in research.sources:
        quality = quality_for(src.source_type if isinstance(src.source_type, SourceType)
                              else SourceType(src.source_type))
        by_url[src.url.strip()] = (quality, src.published_date)

    for finding in research.findings:
        qualities: list[int] = []
        dates: list[str | None] = []
        for url in finding.source_urls:
            match = by_url.get(url.strip())
            if match:
                qualities.append(match[0])
                dates.append(match[1])
        finding.confidence = score_confidence(
            source_qualities=qualities,
            num_supporting=len(qualities),
            published_dates=dates,
            directness=finding.confidence,
            now_year=now_year,
        )
    return research
