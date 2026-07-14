"""Report generator agent.

Turns the merged evidence + critique into the final structured `Report`. This is
where CLAUDE.md's product invariants are *enforced in code*, not merely
requested in the prompt:

1. Every `[Sx]` citation must resolve to a real merged source. Dangling
   citations (e.g. `[S99]` when only S1-S5 exist) are rejected and the report
   agent re-prompts. This is the machine-checkable core of "no citation, no
   unqualified claim".
2. The report must actually cite sources (at least one valid citation) — a
   citation-free report is rejected.
3. Every contradiction the critic found is force-surfaced into
   `risks_limitations`. Rather than trust the prompt, we append any missing ones
   in code so the invariant holds even if a prompt change smooths it over.

If validation still fails after the configured retries, the run fails explicitly
(`ReportValidationError`) rather than emitting an untrustworthy report.
"""
from __future__ import annotations

import logging

from ..llm.base import LLMBackend
from ..llm.client import LLMError, as_untrusted_data
from ..models.critique import Critique
from ..models.plan import Plan
from ..models.report import Report, referenced_source_ids
from ..models.research import SubquestionResearch
from ..models.sources import MergedSource

logger = logging.getLogger("athena.report")


class ReportValidationError(LLMError):
    """The generated report could not satisfy the citation invariants."""


REPORT_SYSTEM = """You are the Report generator in a multi-agent research system.

You produce the final, polished research report from already-gathered findings,
merged sources, and a critic's notes. Rules:

- Use ONLY the provided findings and sources. Never invent sources, URLs, or
  facts.
- Every factual claim MUST cite its supporting source(s) inline using their ids
  in square brackets, e.g. [S1] or [S2][S4]. Only use ids that appear in the
  provided source list. A claim with no citation is not allowed — either cite it
  or drop it.
- If evidence is weak or conflicting, say so honestly and soften the claim.
- Put the critic's contradictions and any major caveats into risks_limitations.
- Choose section types to fit the question: use "comparison_table" for
  side-by-side comparisons, "list" for enumerations, "text" otherwise.
- Set each section's confidence to exactly "High", "Medium", or "Low".

Return ONLY a JSON object with exactly these keys:
{"title": str,
 "executive_summary": str,
 "sections": [{"heading": str, "type": "text"|"comparison_table"|"list",
               "confidence": "High"|"Medium"|"Low",
               "body": str|null, "list_items": [str]|null,
               "table": {"columns": [str], "rows": [[str]]}|null}],
 "risks_limitations": [str],
 "next_steps": [str]}
No prose, no code fences."""


def _render_findings(researches: list[SubquestionResearch]) -> str:
    lines: list[str] = []
    for research in researches:
        lines.append(f"Subquestion: {research.subquestion}")
        for finding in research.findings:
            urls = ", ".join(finding.source_urls) if finding.source_urls else "none"
            lines.append(f"  - [{finding.confidence.value}] {finding.claim} (urls: {urls})")
    return "\n".join(lines)


def _render_sources(sources: list[MergedSource]) -> str:
    return "\n".join(
        f"{s.id}: {s.title} — {s.url} (type={s.source_type.value}, quality={s.quality}/5)"
        for s in sources
    )


def _render_critique(critique: Critique) -> str:
    lines = [f"Overall: {critique.overall_note}"]
    if critique.gaps:
        lines.append("Gaps: " + "; ".join(critique.gaps))
    if critique.weak_claims:
        lines.append("Weak claims: " + "; ".join(critique.weak_claims))
    if critique.contradictions:
        lines.append("Contradictions:")
        for c in critique.contradictions:
            lines.append(f"  - {c.claim_a} VS {c.claim_b} ({c.note})")
    return "\n".join(lines)


def _contradiction_line(claim_a: str, claim_b: str, note: str) -> str:
    base = f"Contradiction: \"{claim_a}\" conflicts with \"{claim_b}\""
    return f"{base} — {note}" if note else base


def enforce_contradictions_surfaced(report: Report, critique: Critique) -> Report:
    """Guarantee every critic contradiction appears in risks_limitations.

    Matching is done on the claim texts so we don't duplicate a caveat the model
    already wrote in its own words; anything missing is appended verbatim.
    """
    existing = "\n".join(report.risks_limitations).lower()
    for c in critique.contradictions:
        if c.claim_a.lower() in existing and c.claim_b.lower() in existing:
            continue
        report.risks_limitations.append(
            _contradiction_line(c.claim_a, c.claim_b, c.note)
        )
    return report


def _citation_problems(report: Report, valid_ids: set[str]) -> list[str]:
    """Return human-readable citation problems; empty list means the report is OK."""
    referenced = referenced_source_ids(report)
    problems: list[str] = []
    dangling = sorted(referenced - valid_ids)
    if dangling:
        problems.append(
            f"cites non-existent source ids {dangling}; only {sorted(valid_ids)} exist"
        )
    if not (referenced & valid_ids):
        problems.append("the report contains no valid [Sx] citations")
    return problems


async def _generate_validated(
    *,
    llm: LLMBackend,
    system: str,
    user: str,
    valid_ids: set[str],
    max_validation_retries: int,
) -> Report:
    """Generate a Report and re-prompt until it satisfies the citation invariants.

    Raises `ReportValidationError` if the invariants can't be met.
    """
    attempt_user = user
    last_problems: list[str] = []
    for attempt in range(max_validation_retries + 1):
        report = await llm.complete_json(system=system, user=attempt_user, schema=Report)
        problems = _citation_problems(report, valid_ids)
        if not problems:
            return report
        last_problems = problems
        logger.warning(
            "Report failed citation validation (attempt %d/%d): %s",
            attempt + 1,
            max_validation_retries + 1,
            "; ".join(problems),
        )
        # Give the model concrete corrective feedback on the next attempt.
        attempt_user = (
            user
            + "\n\nYour previous attempt was rejected: "
            + "; ".join(problems)
            + ". Fix these and cite only the listed source ids."
        )
    raise ReportValidationError(
        "report failed citation validation after retries: " + "; ".join(last_problems)
    )


async def generate_report(
    query: str,
    plan: Plan,
    researches: list[SubquestionResearch],
    sources: list[MergedSource],
    critique: Critique,
    *,
    llm: LLMBackend,
    max_validation_retries: int = 2,
) -> Report:
    """Produce the final validated `Report`."""
    valid_ids = {s.id for s in sources}
    evidence = (
        f"FINDINGS:\n{_render_findings(researches)}\n\n"
        f"SOURCES (cite by these ids only):\n{_render_sources(sources)}\n\n"
        f"CRITIC NOTES:\n{_render_critique(critique)}"
    )
    user = (
        f"Research question: {query}\n"
        f"Requested output mode: {plan.output_mode.value}\n\n"
        + as_untrusted_data("evidence", evidence)
        + "\n\nWrite the Report JSON now, citing sources by their [Sx] ids."
    )
    report = await _generate_validated(
        llm=llm,
        system=REPORT_SYSTEM,
        user=user,
        valid_ids=valid_ids,
        max_validation_retries=max_validation_retries,
    )
    # Invariant: contradictions the critic found must surface in risks_limitations.
    return enforce_contradictions_surfaced(report, critique)
