"""Planner + Researcher agent behavior, including failure degradation."""
from __future__ import annotations

from app.agents.planner import plan_research
from app.agents.researcher import research_all, research_subquestion
from app.llm.client import LLMError
from app.models.plan import Plan
from app.models.research import SubquestionResearch
from app.search.client import SearchResult


async def test_planner_returns_plan(plan):
    from tests.conftest import ScriptedLLM

    llm = ScriptedLLM(plan)
    result = await plan_research("compare A and B", llm=llm)
    assert isinstance(result, Plan)
    assert result.subquestions == plan.subquestions
    assert llm.json_schemas == [Plan]  # planner asked for the Plan schema


async def test_researcher_returns_findings(plan):
    from tests.conftest import FakeSearch, ScriptedLLM

    research = await research_subquestion(
        "What is A?",
        llm=ScriptedLLM(plan),
        search=FakeSearch(),
        max_results=3,
    )
    assert isinstance(research, SubquestionResearch)
    assert research.subquestion == "What is A?"
    assert research.findings and research.sources


async def test_researcher_no_sources_degrades_to_empty(plan):
    from tests.conftest import FakeSearch, ScriptedLLM

    research = await research_subquestion(
        "What is A?",
        llm=ScriptedLLM(plan),
        search=FakeSearch(default=[]),  # nothing retrieved
        max_results=3,
    )
    assert research.findings == []
    assert research.sources == []


async def test_researcher_llm_error_degrades_subquestion(plan):
    from tests.conftest import FakeSearch

    class BoomLLM:
        async def complete_json(self, **kwargs):
            raise LLMError("boom")

    research = await research_subquestion(
        "What is A?",
        llm=BoomLLM(),
        search=FakeSearch(
            default=[SearchResult(title="t", url="https://a.com/1", content="c")]
        ),
        max_results=3,
    )
    # One subquestion failing degrades to empty rather than raising.
    assert research.findings == []
    assert research.sources == []


async def test_research_all_preserves_order(plan):
    from tests.conftest import FakeSearch, ScriptedLLM

    subqs = ["What is A?", "What is B?", "What is C?"]
    results = await research_all(
        subqs, llm=ScriptedLLM(plan), search=FakeSearch(), max_results=3, stagger=0.0
    )
    assert [r.subquestion for r in results] == subqs


async def test_research_all_calls_on_done_per_subquestion(plan):
    from tests.conftest import FakeSearch, ScriptedLLM

    seen: list[str] = []

    async def on_done(research):
        seen.append(research.subquestion)

    subqs = ["What is A?", "What is B?", "What is C?"]
    await research_all(
        subqs, llm=ScriptedLLM(plan), search=FakeSearch(), max_results=3,
        stagger=0.0, on_done=on_done,
    )
    assert sorted(seen) == sorted(subqs)  # fired once per subquestion
