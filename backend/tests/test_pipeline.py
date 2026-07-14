"""End-to-end pipeline: query in -> critiqued, cited report out.

This is the Milestone 2 acceptance test (roadmap M2.3). It exercises the full
five-stage LangGraph state machine with fakes and the in-memory repository.
"""
from __future__ import annotations

import pytest

# The graph needs LangGraph; skip cleanly if it isn't installed.
pytest.importorskip("langgraph")

from app.db.repository import InMemoryRepository  # noqa: E402
from app.models.critique import Critique  # noqa: E402
from app.models.report import Report  # noqa: E402
from app.orchestration.graph import PipelineDeps, run_research  # noqa: E402


def _deps(plan, settings, *, search):
    from tests.conftest import ScriptedLLM

    return PipelineDeps(
        llm=ScriptedLLM(plan),
        search=search,
        repo=InMemoryRepository(),
        settings=settings,
    )


async def test_pipeline_happy_path(plan, test_settings):
    from tests.conftest import FakeSearch

    deps = _deps(plan, test_settings, search=FakeSearch())
    repo = deps.repo

    session_id = await repo.create_session("compare A, B, C")
    state = await run_research(session_id, "compare A, B, C", deps)

    # The five stages ran: plan, research, merge, critique, report.
    assert isinstance(state["critique"], Critique)
    assert isinstance(state["report"], Report)
    assert state["merged_sources"]

    record = await repo.get_session(session_id)
    assert record.status == "completed"
    assert record.report is not None
    assert record.plan is not None and record.plan.subquestions == plan.subquestions
    # The executive summary is stored as the preview.
    assert record.summary == record.report.executive_summary

    # One distinct source per subquestion, with stable ids and derived quality.
    assert [s.id for s in record.sources] == ["S1", "S2", "S3"]
    assert all(s.quality == 5 for s in record.sources)  # official_docs


async def test_pipeline_surfaces_contradictions_in_report(plan, test_settings):
    from tests.conftest import FakeSearch

    deps = _deps(plan, test_settings, search=FakeSearch())
    repo = deps.repo

    session_id = await repo.create_session("compare A, B, C")
    await run_research(session_id, "compare A, B, C", deps)

    record = await repo.get_session(session_id)
    # The critic's contradiction (fast vs slow) must appear in risks_limitations,
    # even though the fake report left that list empty — enforced in code.
    risks_text = "\n".join(record.report.risks_limitations).lower()
    assert "fast" in risks_text and "slow" in risks_text


async def test_pipeline_no_sources_is_explicit_failure(plan, test_settings):
    from tests.conftest import FakeSearch

    deps = _deps(plan, test_settings, search=FakeSearch(default=[]))
    repo = deps.repo

    session_id = await repo.create_session("obscure query")
    state = await run_research(session_id, "obscure query", deps)

    # Thin/zero sources is surfaced as a failure state, not a report from nothing.
    # The critic and report stages never run.
    assert state.get("error") == "no_sources"
    assert "report" not in state
    record = await repo.get_session(session_id)
    assert record.status == "failed_no_sources"
    assert record.report is None
