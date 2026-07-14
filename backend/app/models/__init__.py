"""Pydantic data contracts shared between agent stages.

These are THE contract every agent reads and writes (CLAUDE.md "Data
contracts"). If an agent's real output shape drifts from these models, that's a
bug. Milestone 2 adds the Critique and Report contracts; the structured Report
replaces Milestone 1's plain summary as the pipeline's final output.
"""
from .critique import Contradiction, Critique
from .enums import (
    QUALITY_BY_SOURCE_TYPE,
    Confidence,
    OutputMode,
    SourceType,
    quality_for,
)
from .plan import Plan
from .report import (
    CITATION_RE,
    ComparisonTable,
    Report,
    ReportSection,
    SectionType,
    referenced_source_ids,
)
from .research import Finding, SourceItem, SubquestionResearch
from .sources import MergedSource, merge_sources

__all__ = [
    "Confidence",
    "OutputMode",
    "SourceType",
    "QUALITY_BY_SOURCE_TYPE",
    "quality_for",
    "Plan",
    "Finding",
    "SourceItem",
    "SubquestionResearch",
    "MergedSource",
    "merge_sources",
    "Contradiction",
    "Critique",
    "SectionType",
    "ComparisonTable",
    "ReportSection",
    "Report",
    "referenced_source_ids",
    "CITATION_RE",
]
