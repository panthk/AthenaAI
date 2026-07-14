"""Typed state passed between LangGraph nodes.

Each stage reads and writes typed fields on this state rather than a freeform
blob, which is what keeps the pipeline debuggable and lets a later session
improve one stage without touching the others (CLAUDE.md architecture notes).
"""
from __future__ import annotations

from typing import TypedDict

from ..models.critique import Critique
from ..models.plan import Plan
from ..models.report import Report
from ..models.research import SubquestionResearch
from ..models.sources import MergedSource


class ResearchState(TypedDict, total=False):
    """Shared state for the pipeline graph. `total=False` so each node only
    needs to populate the fields it produces."""

    session_id: str
    query: str
    plan: Plan
    researches: list[SubquestionResearch]
    merged_sources: list[MergedSource]
    critique: Critique
    report: Report
    error: str  # set to an explicit failure code, e.g. "no_sources"
