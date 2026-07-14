"""Critique contract — output of the Critic agent.

Shape (CLAUDE.md "Data contracts"):
    { gaps[], contradictions: [{claim_a, claim_b, note}], weak_claims[], overall_note }

The critic reads the full merged evidence set and reports its weaknesses. The
contradictions it finds are later force-surfaced into the report's
`risks_limitations` (a product invariant), so this contract is the single source
of truth for "what's wrong with the evidence."
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class Contradiction(BaseModel):
    """Two claims from the evidence set that disagree."""

    claim_a: str
    claim_b: str
    note: str = ""


class Critique(BaseModel):
    """The critic's assessment of the merged evidence."""

    gaps: list[str] = Field(default_factory=list)
    contradictions: list[Contradiction] = Field(default_factory=list)
    weak_claims: list[str] = Field(default_factory=list)
    overall_note: str = ""
