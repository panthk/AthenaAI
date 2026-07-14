"""Shared test fixtures and lightweight fakes.

The fakes are duck-typed against the real `LLMClient` / `SearchClient` surfaces
the agents depend on, so no network or database is needed anywhere in the suite.
"""
from __future__ import annotations

import re

import pytest

from app.config import Settings
from app.models.critique import Contradiction, Critique
from app.models.enums import Confidence, OutputMode, SourceType
from app.models.plan import Plan
from app.models.report import Report, ReportSection, SectionType
from app.models.research import Finding, SourceItem, SubquestionResearch
from app.search.client import SearchResult

_SUBQ_RE = re.compile(r"Subquestion:\s*(.+)")


def _parse_subquestion(user: str) -> str:
    match = _SUBQ_RE.search(user)
    return match.group(1).strip() if match else "unknown"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "x"


def default_critique() -> Critique:
    """A critique with exactly one contradiction, so tests can verify it is
    force-surfaced into the report's risks_limitations."""
    return Critique(
        gaps=["pricing detail is thin"],
        contradictions=[
            Contradiction(
                claim_a="Source A says X is fast",
                claim_b="Source B says X is slow",
                note="benchmarks disagree",
            )
        ],
        weak_claims=["the scalability claim relies on one blog"],
        overall_note="Evidence is moderate.",
    )


def default_report() -> Report:
    """A valid report citing [S1]. Deliberately leaves risks_limitations empty
    so the contradiction-surfacing enforcement has something to add."""
    return Report(
        title="Test Report",
        executive_summary="A and B differ [S1].",
        sections=[
            ReportSection(
                heading="Overview",
                type=SectionType.text,
                confidence=Confidence.high,
                body="The evidence shows a clear answer [S1].",
            )
        ],
        risks_limitations=[],
        next_steps=["read more"],
    )


class ScriptedLLM:
    """A deterministic stand-in for LLMClient covering every agent schema.

    - Plan requests return a fixed plan.
    - SubquestionResearch requests derive a unique source/finding from the
      subquestion text (so merge produces distinct, stable sources).
    - Critique / Report requests return the configured (or default) objects.
    - complete_text returns a canned string.
    """

    def __init__(
        self,
        plan: Plan,
        *,
        critique: Critique | None = None,
        report: Report | None = None,
        text: str = "Summary of findings [S1].",
    ):
        self.plan = plan
        self.critique = critique if critique is not None else default_critique()
        self.report = report if report is not None else default_report()
        self.text = text
        self.json_schemas: list[type] = []
        self.text_calls: list[str] = []

    async def complete_json(self, *, system, user, schema, max_tokens: int = 2000):
        self.json_schemas.append(schema)
        if schema is Plan:
            return self.plan
        if schema is Critique:
            return self.critique
        if schema is Report:
            return self.report
        if schema is SubquestionResearch:
            sq = _parse_subquestion(user)
            slug = _slug(sq)
            url = f"https://example.com/{slug}"
            return SubquestionResearch(
                subquestion=sq,
                findings=[
                    Finding(
                        claim=f"Answer for {sq}",
                        confidence=Confidence.high,
                        source_urls=[url],
                    )
                ],
                sources=[
                    SourceItem(
                        title=f"Doc {slug}",
                        url=url,
                        domain="example.com",
                        source_type=SourceType.official_docs,
                        snippet="snippet",
                    )
                ],
            )
        raise AssertionError(f"Unexpected schema requested: {schema}")

    async def complete_text(self, *, system, user, max_tokens: int = 2000) -> str:
        self.text_calls.append(user)
        return self.text


class FakeSearch:
    """Returns preset search results regardless of query."""

    def __init__(self, default: list[SearchResult] | None = None):
        self._default = default if default is not None else [
            SearchResult(
                title="Example",
                url="https://example.com/x",
                content="content",
                domain="example.com",
            )
        ]
        self.queries: list[str] = []

    async def search(self, query: str, *, max_results: int | None = None):
        self.queries.append(query)
        return list(self._default)


@pytest.fixture
def plan() -> Plan:
    return Plan(
        title="Test plan",
        output_mode=OutputMode.standard,
        objectives=["understand X"],
        subquestions=["What is A?", "What is B?", "What is C?"],
        source_preferences=["official documentation"],
    )


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        anthropic_api_key="test",
        tavily_api_key="test",
        subquestion_stagger_seconds=0.0,
        llm_max_retries=3,
        llm_max_parse_retries=1,
        search_max_results=3,
        auto_create_tables=False,
    )
