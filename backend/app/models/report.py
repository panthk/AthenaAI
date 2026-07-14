"""Report contract — output of the Report generator (and Refine).

Shape (CLAUDE.md "Data contracts"):
    { title, executive_summary,
      sections: [{heading, type: text|comparison_table|list,
                  body?, list_items?, table?, confidence}],
      risks_limitations, next_steps[] }

Inline citations inside a section's `body` (and list items / table cells) use
`[S1]`-style markers matching the merged source ids. This module also owns the
citation helpers used to *enforce* those invariants in the report agent, since
CLAUDE.md requires enforcement in validation, not just in the prompt.
"""
from __future__ import annotations

import re

from pydantic import BaseModel, Field

from .enums import Confidence, SourceType  # noqa: F401 (SourceType re-exported for convenience)
from enum import Enum


# Matches a citation marker like [S1] or [S12].
CITATION_RE = re.compile(r"\[(S\d+)\]")


class SectionType(str, Enum):
    """The shape a report section takes."""

    text = "text"
    comparison_table = "comparison_table"
    list = "list"


class ComparisonTable(BaseModel):
    """A simple column/row table for comparison-mode sections."""

    columns: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)


class ReportSection(BaseModel):
    """One section of the report. Only the field matching `type` is required to
    be populated, but all are allowed so the shape stays uniform."""

    heading: str
    type: SectionType
    confidence: Confidence
    body: str | None = None
    list_items: list[str] | None = None
    table: ComparisonTable | None = None


class Report(BaseModel):
    """The final user-facing research report."""

    title: str
    executive_summary: str
    sections: list[ReportSection] = Field(default_factory=list)
    risks_limitations: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)


def _section_text_blobs(section: ReportSection) -> list[str]:
    """All free-text fragments in a section where a citation could appear."""
    blobs: list[str] = []
    if section.body:
        blobs.append(section.body)
    if section.list_items:
        blobs.extend(section.list_items)
    if section.table:
        blobs.extend(section.table.columns)
        for row in section.table.rows:
            blobs.extend(row)
    return blobs


def referenced_source_ids(report: Report) -> set[str]:
    """Every `[Sx]` id referenced anywhere in the report."""
    ids: set[str] = set()
    for blob in [report.executive_summary, *report.risks_limitations]:
        ids.update(CITATION_RE.findall(blob))
    for section in report.sections:
        for blob in _section_text_blobs(section):
            ids.update(CITATION_RE.findall(blob))
    return ids
