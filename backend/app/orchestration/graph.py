"""The pipeline as an explicit LangGraph state machine.

Milestone 2 wires the full mandated stage order (CLAUDE.md architecture):

    intake -> planning -> researching -> merging -> critiquing -> reporting -> END
                                             |
                                             +-- (no sources) --> END

The stage ORDER is fixed and non-negotiable: all subquestion research must be
merged before the critic runs, and the critic must run before the report
generator — the critique step is what makes this "evidence over confidence"
rather than a single-pass answer. Refine is the optional 5th stage; it runs
outside this graph, on demand, via `orchestration.refine.run_refine`.

Note on failure handling (PRD §16): the pipeline is intentionally LINEAR, per
CLAUDE.md's condensed 5-stage design — there is no critic->research loop. The
"unsupported claim" half of §16 is handled inside the report agent (citation
enforcement drops/qualifies unsupported claims); the "thin sources" half is the
explicit `failed_no_sources` state below.

Each node is a small closure over injected dependencies (`PipelineDeps`) so the
whole graph is trivially testable with fakes.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

from langgraph.graph import END, START, StateGraph

from ..agents.critic import critique_evidence
from ..agents.planner import plan_research
from ..agents.report import ReportValidationError, generate_report
from ..agents.researcher import research_all
from ..config import Settings, get_settings
from ..db.repository import ResearchRepository
from ..llm import get_llm_client
from ..llm.base import LLMBackend
from ..logging_events import log_event
from ..models.research import SubquestionResearch
from ..models.sources import merge_sources
from ..search.client import SearchClient
from .progress import ProgressStore, get_progress_store
from .state import ResearchState

logger = logging.getLogger("athena.pipeline")


@dataclass
class PipelineDeps:
    """Everything the graph nodes need, injected for testability."""

    llm: LLMBackend
    search: SearchClient
    repo: ResearchRepository
    settings: Settings
    # Live progress feed; defaults to the process-wide store.
    progress: ProgressStore = field(default_factory=get_progress_store)


def build_graph(deps: PipelineDeps):
    """Compile the Milestone 2 pipeline graph for the given dependencies."""

    def note(session_id: str, phase: str, message: str) -> None:
        """Record a live progress event for the feed."""
        deps.progress.add(session_id, phase, message)

    async def intake(state: ResearchState) -> dict:
        log_event(state["session_id"], "query_submitted", query=state["query"])
        note(state["session_id"], "intake", "Research started")
        await deps.repo.update_status(state["session_id"], "planning")
        return {}

    async def planning(state: ResearchState) -> dict:
        note(state["session_id"], "planning", "Planning the research…")
        plan = await plan_research(state["query"], llm=deps.llm)
        await deps.repo.save_plan(state["session_id"], plan)
        log_event(
            state["session_id"], "plan_created", subquestions=len(plan.subquestions)
        )
        note(
            state["session_id"],
            "planning",
            f"Created a plan with {len(plan.subquestions)} subquestions",
        )
        await deps.repo.update_status(state["session_id"], "researching")
        return {"plan": plan}

    async def researching(state: ResearchState) -> dict:
        session_id = state["session_id"]
        subquestions = state["plan"].subquestions
        note(
            session_id,
            "researching",
            f"Searching sources for {len(subquestions)} subquestions…",
        )

        async def on_done(research: SubquestionResearch) -> None:
            # Fires as each subquestion finishes, giving live progress during the
            # longest phase of the run.
            note(
                session_id,
                "researching",
                f"Researched: {research.subquestion} ({len(research.sources)} sources)",
            )

        researches = await research_all(
            subquestions,
            llm=deps.llm,
            search=deps.search,
            max_results=deps.settings.search_max_results,
            stagger=deps.settings.subquestion_stagger_seconds,
            on_done=on_done,
        )
        for research in researches:
            log_event(
                session_id,
                "search_executed",
                subquestion=research.subquestion,
                sources=len(research.sources),
            )
        return {"researches": researches}

    async def merging(state: ResearchState) -> dict:
        merged = merge_sources(state["researches"])
        await deps.repo.save_sources(state["session_id"], merged)
        for source in merged:
            log_event(
                state["session_id"], "source_retrieved", source_id=source.id, url=source.url
            )
        if not merged:
            # Zero/thin sources is an explicit failure state, not a report from
            # nothing (CLAUDE.md risk area).
            note(state["session_id"], "failed", "No usable sources found — stopping")
            await deps.repo.update_status(state["session_id"], "failed_no_sources")
            return {"merged_sources": [], "error": "no_sources"}
        note(state["session_id"], "merging", f"Merged {len(merged)} unique sources")
        return {"merged_sources": merged}

    async def critiquing(state: ResearchState) -> dict:
        await deps.repo.update_status(state["session_id"], "critiquing")
        note(state["session_id"], "critiquing", "Critiquing the evidence…")
        critique = await critique_evidence(
            state["query"], state["researches"], state["merged_sources"], llm=deps.llm
        )
        log_event(
            state["session_id"],
            "critique_generated",
            contradictions=len(critique.contradictions),
            gaps=len(critique.gaps),
        )
        note(
            state["session_id"],
            "critiquing",
            f"Critique complete — {len(critique.contradictions)} contradiction(s), "
            f"{len(critique.gaps)} gap(s)",
        )
        return {"critique": critique}

    async def reporting(state: ResearchState) -> dict:
        await deps.repo.update_status(state["session_id"], "reporting")
        note(state["session_id"], "reporting", "Writing the report…")
        try:
            report = await generate_report(
                state["query"],
                state["plan"],
                state["researches"],
                state["merged_sources"],
                state["critique"],
                llm=deps.llm,
                max_validation_retries=deps.settings.report_max_validation_retries,
            )
        except ReportValidationError:
            # Couldn't produce a citation-valid report; surface as explicit failure
            # rather than emitting an untrustworthy one.
            logger.warning("Report validation failed for %s", state["session_id"])
            note(state["session_id"], "failed", "Could not produce a valid report")
            await deps.repo.update_status(state["session_id"], "failed_report")
            return {"error": "report_validation"}
        await deps.repo.save_report(state["session_id"], report)
        log_event(
            state["session_id"], "report_generated", sections=len(report.sections)
        )
        note(
            state["session_id"],
            "completed",
            f"Report ready — {len(report.sections)} sections",
        )
        await deps.repo.update_status(state["session_id"], "completed")
        return {"report": report}

    def after_merging(state: ResearchState) -> str:
        return "stop" if state.get("error") == "no_sources" else "continue"

    graph = StateGraph(ResearchState)
    graph.add_node("intake", intake)
    graph.add_node("planning", planning)
    graph.add_node("researching", researching)
    graph.add_node("merging", merging)
    graph.add_node("critiquing", critiquing)
    graph.add_node("reporting", reporting)

    graph.add_edge(START, "intake")
    graph.add_edge("intake", "planning")
    graph.add_edge("planning", "researching")
    graph.add_edge("researching", "merging")
    graph.add_conditional_edges(
        "merging", after_merging, {"continue": "critiquing", "stop": END}
    )
    graph.add_edge("critiquing", "reporting")
    graph.add_edge("reporting", END)
    return graph.compile()


async def run_research(session_id: str, query: str, deps: PipelineDeps) -> ResearchState:
    """Run the whole pipeline for one session and return the final state.

    Any unexpected error marks the session failed rather than leaving it stuck
    in an intermediate status.
    """
    graph = build_graph(deps)
    try:
        return await graph.ainvoke({"session_id": session_id, "query": query})
    except Exception:  # noqa: BLE001 - surface as a failed run, don't crash the worker
        logger.exception("Pipeline failed for session %s", session_id)
        await deps.repo.update_status(session_id, "failed")
        raise


def build_default_deps(
    repo: ResearchRepository, provider: str | None = None
) -> PipelineDeps:
    """Construct production dependencies.

    The LLM client is chosen by `provider` when given (the per-request choice
    from the UI), otherwise by the configured `LLM_PROVIDER` default.
    """
    settings = get_settings()
    return PipelineDeps(
        llm=get_llm_client(settings, provider),
        search=SearchClient(settings=settings),
        repo=repo,
        settings=settings,
    )
