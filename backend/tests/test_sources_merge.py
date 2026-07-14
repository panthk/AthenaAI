"""Source quality mapping + deterministic merge behavior."""
from __future__ import annotations

from app.models.enums import SourceType, quality_for
from app.models.research import SourceItem, SubquestionResearch
from app.models.sources import merge_sources


def _research(subq: str, sources: list[SourceItem]) -> SubquestionResearch:
    return SubquestionResearch(subquestion=subq, findings=[], sources=sources)


def test_quality_mapping_extremes_and_fallback():
    assert quality_for(SourceType.official_docs) == 5
    assert quality_for(SourceType.academic_paper) == 5
    assert quality_for(SourceType.forum) == 1
    assert quality_for(SourceType.web) == 2  # neutral fallback


def test_merge_dedupes_by_url_and_assigns_stable_ids():
    r1 = _research(
        "q1",
        [
            SourceItem(title="A", url="https://a.com/1", source_type=SourceType.official_docs),
            SourceItem(title="B", url="https://b.com/2", source_type=SourceType.forum),
        ],
    )
    r2 = _research(
        "q2",
        [
            # duplicate of A — must be dropped
            SourceItem(title="A dup", url="https://a.com/1", source_type=SourceType.news),
            SourceItem(title="C", url="https://c.com/3", source_type=SourceType.academic_paper),
        ],
    )

    merged = merge_sources([r1, r2])

    assert [m.id for m in merged] == ["S1", "S2", "S3"]
    assert [m.url for m in merged] == [
        "https://a.com/1",
        "https://b.com/2",
        "https://c.com/3",
    ]
    # First encounter wins; the later duplicate's data is ignored.
    assert merged[0].title == "A"
    assert merged[0].quality == 5  # official_docs
    assert merged[1].quality == 1  # forum
    assert merged[2].quality == 5  # academic_paper


def test_merge_derives_domain_when_missing():
    merged = merge_sources(
        [_research("q", [SourceItem(title="T", url="https://www.example.com/p")])]
    )
    assert merged[0].domain == "example.com"


def test_merge_empty_input():
    assert merge_sources([]) == []
