"""Refine agent — the optional 5th stage (CLAUDE.md architecture).

Takes a previously generated report, the same canonical sources, and a user
instruction, and returns a new `Report` of the same shape. It reuses the report
agent's citation enforcement so a refined report is held to exactly the same
invariants as the original (no dangling citations, at least one valid citation).

Refine does not re-run search or the critic; it reworks the existing report
against the existing evidence per the user's instruction (PRD §13.2 follow-up
flow).
"""
from __future__ import annotations

from ..llm.base import LLMBackend
from ..llm.client import as_untrusted_data
from ..models.report import Report
from ..models.sources import MergedSource
from .report import _generate_validated

REFINE_SYSTEM = """You are the Refine agent in a multi-agent research system.

You are given an existing research report, the canonical list of sources it was
built from, and a user instruction for how to change it. Produce a REVISED
report of the same JSON shape.

Rules:
- Follow the user's instruction (e.g. "focus only on X", "make it shorter",
  "add a comparison table").
- Use ONLY the provided sources. Never invent sources or facts.
- Keep every factual claim cited inline with [Sx] ids from the provided source
  list. Only use ids that exist. A claim with no citation is not allowed.
- Preserve honesty about uncertainty and keep relevant risks_limitations.

Return ONLY the Report JSON object with the same keys as the input report.
No prose, no code fences."""


async def refine_report(
    previous_report: Report,
    sources: list[MergedSource],
    instruction: str,
    *,
    llm: LLMBackend,
    max_validation_retries: int = 2,
) -> Report:
    """Produce a validated, revised `Report` per the user instruction."""
    valid_ids = {s.id for s in sources}
    context = (
        f"PREVIOUS REPORT (JSON):\n{previous_report.model_dump_json(indent=2)}\n\n"
        f"SOURCES (cite by these ids only):\n"
        + "\n".join(f"{s.id}: {s.title} — {s.url}" for s in sources)
    )
    user = (
        f"User instruction: {instruction}\n\n"
        + as_untrusted_data("context", context)
        + "\n\nReturn the revised Report JSON now."
    )
    return await _generate_validated(
        llm=llm,
        system=REFINE_SYSTEM,
        user=user,
        valid_ids=valid_ids,
        max_validation_retries=max_validation_retries,
    )
