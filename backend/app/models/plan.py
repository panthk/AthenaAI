"""Plan contract — output of the Planner agent.

Shape (CLAUDE.md "Data contracts"):
    { title, output_mode, objectives[], subquestions[3-6], source_preferences[] }
"""
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from .enums import OutputMode


class Plan(BaseModel):
    """A structured research plan produced from the user's question."""

    title: str
    output_mode: OutputMode
    objectives: list[str] = Field(default_factory=list)
    # 3-6 subquestions is a hard bound from the data contract.
    subquestions: list[str] = Field(min_length=3, max_length=6)
    source_preferences: list[str] = Field(default_factory=list)

    @field_validator("subquestions")
    @classmethod
    def _clean_subquestions(cls, value: list[str]) -> list[str]:
        """Drop blank entries and re-check the 3-6 bound after cleaning."""
        cleaned = [s.strip() for s in value if s and s.strip()]
        if not (3 <= len(cleaned) <= 6):
            raise ValueError("subquestions must contain between 3 and 6 non-empty items")
        return cleaned
