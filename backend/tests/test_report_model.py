"""Report/Critique contract validation and citation extraction."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models.critique import Critique
from app.models.enums import Confidence
from app.models.report import (
    ComparisonTable,
    Report,
    ReportSection,
    SectionType,
    referenced_source_ids,
)


def _report(**overrides) -> Report:
    base = dict(
        title="t",
        executive_summary="summary",
        sections=[],
        risks_limitations=[],
        next_steps=[],
    )
    base.update(overrides)
    return Report(**base)


def test_referenced_ids_across_all_fields():
    report = _report(
        executive_summary="intro [S1]",
        risks_limitations=["a risk [S2]"],
        sections=[
            ReportSection(
                heading="h",
                type=SectionType.text,
                confidence=Confidence.high,
                body="text [S3] and [S3]",
            ),
            ReportSection(
                heading="l",
                type=SectionType.list,
                confidence=Confidence.low,
                list_items=["item [S4]"],
            ),
            ReportSection(
                heading="c",
                type=SectionType.comparison_table,
                confidence=Confidence.medium,
                table=ComparisonTable(columns=["col [S5]"], rows=[["cell [S6]"]]),
            ),
        ],
    )
    assert referenced_source_ids(report) == {"S1", "S2", "S3", "S4", "S5", "S6"}


def test_section_confidence_must_be_enum():
    with pytest.raises(ValidationError):
        ReportSection(heading="h", type=SectionType.text, confidence="great")


def test_section_type_must_be_valid():
    with pytest.raises(ValidationError):
        ReportSection(heading="h", type="paragraph", confidence=Confidence.high)


def test_critique_defaults_empty():
    critique = Critique()
    assert critique.gaps == []
    assert critique.contradictions == []
    assert critique.overall_note == ""
