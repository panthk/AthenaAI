"""Report agent: citation enforcement + contradiction surfacing."""
from __future__ import annotations

import pytest

from app.agents.report import ReportValidationError, generate_report
from app.models.critique import Contradiction, Critique
from app.models.enums import Confidence, OutputMode, SourceType
from app.models.plan import Plan
from app.models.report import Report, ReportSection, SectionType
from app.models.sources import MergedSource


def _sources() -> list[MergedSource]:
    return [
        MergedSource(
            id=f"S{i}",
            title=f"T{i}",
            url=f"https://a.com/{i}",
            domain="a.com",
            source_type=SourceType.web,
            quality=2,
        )
        for i in (1, 2, 3)
    ]


def _plan() -> Plan:
    return Plan(
        title="t",
        output_mode=OutputMode.standard,
        subquestions=["a", "b", "c"],
    )


def _report(exec_summary: str, body: str, risks=None) -> Report:
    return Report(
        title="t",
        executive_summary=exec_summary,
        sections=[
            ReportSection(
                heading="h",
                type=SectionType.text,
                confidence=Confidence.high,
                body=body,
            )
        ],
        risks_limitations=risks or [],
        next_steps=[],
    )


class FixedReportLLM:
    """Returns the same report every call; counts calls to prove retries."""

    def __init__(self, report: Report):
        self.report = report
        self.calls = 0

    async def complete_json(self, *, system, user, schema, max_tokens: int = 2000):
        self.calls += 1
        return self.report

    async def complete_text(self, *, system, user, max_tokens: int = 2000) -> str:
        return ""


async def test_report_happy_path_valid_citation():
    llm = FixedReportLLM(_report("Intro [S1].", "Body [S2]."))
    report = await generate_report(
        "q", _plan(), [], _sources(), Critique(), llm=llm
    )
    assert isinstance(report, Report)


async def test_report_dangling_citation_rejected_after_retries():
    # Cites S99 which doesn't exist -> validation fails every time.
    llm = FixedReportLLM(_report("Intro [S99].", "Body [S99]."))
    with pytest.raises(ReportValidationError):
        await generate_report(
            "q", _plan(), [], _sources(), Critique(), llm=llm, max_validation_retries=1
        )
    assert llm.calls == 2  # initial + 1 retry


async def test_report_without_any_citation_rejected():
    llm = FixedReportLLM(_report("No citations here.", "Still nothing."))
    with pytest.raises(ReportValidationError):
        await generate_report(
            "q", _plan(), [], _sources(), Critique(), llm=llm, max_validation_retries=0
        )


async def test_report_force_surfaces_contradiction():
    critique = Critique(
        contradictions=[
            Contradiction(claim_a="X is fast", claim_b="X is slow", note="disagree")
        ]
    )
    # Report body is valid but omits the contradiction from risks.
    llm = FixedReportLLM(_report("Intro [S1].", "Body [S1].", risks=[]))
    report = await generate_report("q", _plan(), [], _sources(), critique, llm=llm)
    risks = "\n".join(report.risks_limitations).lower()
    assert "fast" in risks and "slow" in risks
