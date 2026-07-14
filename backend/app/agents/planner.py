"""Planner agent.

Interprets the user request and decomposes it into 3-6 subquestions plus an
output mode. Thinks in terms of subquestions and evidence needs — it does NOT
write the final answer (PRD §17). Output is the typed `Plan` contract.
"""
from __future__ import annotations

from ..llm.client import LLMClient
from ..models.plan import Plan

PLANNER_SYSTEM = """You are the Planner in a multi-agent research system.

Your only job is to turn the user's research request into a structured plan. You
do NOT answer the question or write any findings — you decompose it into an
investigation.

Decide:
- title: a short, descriptive title for the research.
- output_mode: one of "brief", "standard", "deep", or "comparison". Use
  "comparison" when the user is comparing options; "brief" for simple factual
  asks; "deep" for broad/complex investigations; "standard" otherwise.
- objectives: 2-5 concrete goals the research must achieve.
- subquestions: BETWEEN 3 AND 6 focused subquestions that together answer the
  request. Each should be independently researchable.
- source_preferences: kinds of sources that would best answer this (e.g.
  "official documentation", "academic papers", "company engineering blogs").

Return ONLY a JSON object with exactly these keys:
{"title": str, "output_mode": str, "objectives": [str], "subquestions": [str],
 "source_preferences": [str]}
No prose, no code fences."""


async def plan_research(query: str, *, llm: LLMClient | None = None) -> Plan:
    """Produce a validated `Plan` for the user's question."""
    llm = llm or LLMClient()
    user = f"Research request:\n{query}\n\nProduce the plan as JSON."
    return await llm.complete_json(system=PLANNER_SYSTEM, user=user, schema=Plan)
