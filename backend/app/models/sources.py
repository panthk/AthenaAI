"""Merged source contract + the deterministic merge routine.

Merged sources are deduped by URL across all subquestions and assigned stable
ids `S1, S2, …` once, in encounter order. `quality` is derived deterministically
from `source_type`. Every downstream agent receives THIS canonical id list — no
agent invents its own ids (CLAUDE.md "Data contracts").
"""
from __future__ import annotations

from urllib.parse import urlparse

from pydantic import BaseModel

from .enums import SourceType, quality_for
from .research import SubquestionResearch


class MergedSource(BaseModel):
    """A canonical, id-stamped source used everywhere downstream."""

    id: str  # stable "S1", "S2", … assigned in encounter order
    title: str
    url: str
    domain: str
    source_type: SourceType
    published_date: str | None = None
    snippet: str = ""
    quality: int  # 1-5, derived deterministically from source_type


def _domain_of(url: str, fallback: str = "") -> str:
    """Best-effort registrable-ish domain from a URL (strips a leading www.)."""
    try:
        netloc = urlparse(url).netloc.lower()
    except ValueError:
        return fallback
    if netloc.startswith("www."):
        netloc = netloc[4:]
    return netloc or fallback


def merge_sources(researches: list[SubquestionResearch]) -> list[MergedSource]:
    """Merge, dedupe by URL, and assign stable ids + deterministic quality.

    Encounter order across subquestions (then within each subquestion's source
    list) determines the id sequence. The first time a URL is seen wins; later
    duplicates are dropped.
    """
    merged: list[MergedSource] = []
    seen: set[str] = set()
    counter = 0

    for research in researches:
        for src in research.sources:
            key = src.url.strip()
            if not key or key in seen:
                continue
            seen.add(key)
            counter += 1
            merged.append(
                MergedSource(
                    id=f"S{counter}",
                    title=src.title,
                    url=key,
                    domain=src.domain or _domain_of(key),
                    source_type=src.source_type,
                    published_date=src.published_date,
                    snippet=src.snippet,
                    quality=quality_for(src.source_type),
                )
            )
    return merged
