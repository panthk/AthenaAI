"""Refine agent: revises a report while keeping the citation invariants."""
from __future__ import annotations

import pytest

from app.agents.refine import refine_report
from app.agents.report import ReportValidationError
from app.models.enums import Confidence, SourceType
from app.models.report import Report, ReportSection, SectionType
from app.models.sources import MergedSource


def _sources() -> list[MergedSource]:
    return [
        MergedSource(
            id="S1",
            title="T1",
            url="https://a.com/1",
            domain="a.com",
            source_type=SourceType.web,
            quality=2,
        )
    ]


def _report(body: str) -> Report:
    return Report(
        title="t",
        executive_summary="Intro [S1].",
        sections=[
            ReportSection(
                heading="h",
                type=SectionType.text,
                confidence=Confidence.high,
                body=body,
            )
        ],
        risks_limitations=[],
        next_steps=[],
    )


class FixedReportLLM:
    def __init__(self, report: Report):
        self.report = report

    async def complete_json(self, *, system, user, schema, max_tokens: int = 2000):
        return self.report

    async def complete_text(self, *, system, user, max_tokens: int = 2000) -> str:
        return ""


async def test_refine_returns_valid_report():
    previous = _report("Original [S1].")
    revised = _report("Shorter [S1].")
    llm = FixedReportLLM(revised)
    result = await refine_report(previous, _sources(), "make it shorter", llm=llm)
    assert isinstance(result, Report)
    assert result.sections[0].body == "Shorter [S1]."


async def test_refine_enforces_citations():
    previous = _report("Original [S1].")
    bad = _report("Now cites [S99].")
    llm = FixedReportLLM(bad)
    with pytest.raises(ReportValidationError):
        await refine_report(
            previous, _sources(), "break it", llm=llm, max_validation_retries=0
        )
