"""Regression locks for product invariants (CLAUDE.md).

These guard invariants that a prompt change could quietly break, per PRD §24 /
CLAUDE.md ("verify this holds in tests"). Milestone 4 pins them explicitly.
"""
from __future__ import annotations

from app.agents.report import enforce_contradictions_surfaced
from app.models.critique import Contradiction, Critique
from app.models.enums import Confidence
from app.models.report import Report, ReportSection, SectionType


def _report(risks: list[str]) -> Report:
    return Report(
        title="t",
        executive_summary="e [S1]",
        sections=[ReportSection(heading="h", type=SectionType.text,
                                confidence=Confidence.high, body="b [S1]")],
        risks_limitations=list(risks),
        next_steps=[],
    )


def test_every_contradiction_is_forced_into_risks():
    critique = Critique(contradictions=[
        Contradiction(claim_a="X is fast", claim_b="X is slow", note="benchmarks differ"),
        Contradiction(claim_a="Y is free", claim_b="Y costs money", note="pricing differs"),
    ])
    report = enforce_contradictions_surfaced(_report(risks=[]), critique)
    text = "\n".join(report.risks_limitations).lower()
    assert "fast" in text and "slow" in text
    assert "free" in text and "costs money" in text


def test_does_not_duplicate_already_surfaced_contradiction():
    critique = Critique(contradictions=[
        Contradiction(claim_a="X is fast", claim_b="X is slow", note="n"),
    ])
    # Report already mentions both claims -> not appended again.
    report = _report(risks=["Note: X is fast but also X is slow in benchmarks."])
    enforce_contradictions_surfaced(report, critique)
    assert len(report.risks_limitations) == 1
