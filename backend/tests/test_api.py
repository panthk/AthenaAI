"""API routes: create -> pipeline -> get / list / sources, plus refine.

Uses the in-memory repository and patches the pipeline's dependency builders so
background tasks run with fakes instead of real LLM/search clients.
"""
from __future__ import annotations

import pytest

pytest.importorskip("langgraph")

from fastapi.testclient import TestClient  # noqa: E402

from app.api import dependencies, routes  # noqa: E402
from app.db.repository import InMemoryRepository  # noqa: E402
from app.main import app  # noqa: E402
from app.orchestration.graph import PipelineDeps  # noqa: E402


@pytest.fixture
def repo() -> InMemoryRepository:
    return InMemoryRepository()


@pytest.fixture
def client(plan, test_settings, repo, monkeypatch):
    from tests.conftest import FakeSearch, ScriptedLLM

    dependencies.set_repository(repo)

    def fake_deps(passed_repo, provider=None) -> PipelineDeps:
        return PipelineDeps(
            llm=ScriptedLLM(plan),
            search=FakeSearch(),
            repo=passed_repo,
            settings=test_settings,
        )

    # Both the research and refine routes build deps via build_default_deps.
    monkeypatch.setattr(routes, "build_default_deps", fake_deps)

    with TestClient(app) as test_client:
        yield test_client

    dependencies.set_repository(None)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_fetch_research(client):
    # TestClient runs the background task before returning the POST response.
    resp = client.post("/research", json={"query": "compare A, B, C"})
    assert resp.status_code == 202
    session_id = resp.json()["id"]

    detail = client.get(f"/research/{session_id}").json()
    assert detail["status"] == "completed"
    assert detail["plan"]["subquestions"]
    assert detail["summary"]
    # Milestone 2: a structured report, not a plain summary.
    assert detail["report"]["title"]
    assert detail["report"]["sections"]

    sources = client.get(f"/research/{session_id}/sources").json()
    assert [s["id"] for s in sources["sources"]] == ["S1", "S2", "S3"]

    listing = client.get("/research").json()
    assert any(s["id"] == session_id for s in listing)


def test_refine_updates_report(client):
    created = client.post("/research", json={"query": "compare A, B, C"}).json()
    session_id = created["id"]

    resp = client.post(
        f"/research/{session_id}/refine", json={"instruction": "make it shorter"}
    )
    assert resp.status_code == 202
    assert resp.json()["status"] == "refining"

    detail = client.get(f"/research/{session_id}").json()
    assert detail["status"] == "completed"
    assert detail["report"]["title"]


def test_create_stores_selected_provider(client):
    resp = client.post(
        "/research", json={"query": "compare A, B, C", "provider": "gemini"}
    )
    assert resp.status_code == 202
    session_id = resp.json()["id"]
    detail = client.get(f"/research/{session_id}").json()
    assert detail["provider"] == "gemini"


def test_create_rejects_unavailable_provider(client):
    # Anthropic is "coming soon" — not a selectable value.
    resp = client.post(
        "/research", json={"query": "q", "provider": "anthropic"}
    )
    assert resp.status_code == 422


def test_refine_unknown_session_404(client):
    resp = client.post("/research/nope/refine", json={"instruction": "x"})
    assert resp.status_code == 404


async def test_refine_without_report_409(client, repo):
    # A session that exists but never produced a report can't be refined.
    session_id = await repo.create_session("bare session")
    resp = client.post(
        f"/research/{session_id}/refine", json={"instruction": "x"}
    )
    assert resp.status_code == 409


def test_metrics_and_evaluation_endpoints(client):
    session_id = client.post("/research", json={"query": "compare A, B, C"}).json()["id"]

    metrics = client.get(f"/research/{session_id}/metrics").json()
    assert metrics["sources_retrieved"] == 3
    assert metrics["sources_used"] >= 1
    assert "citation_coverage" in metrics
    assert metrics["time_to_final_seconds"] is not None  # completed_at was set

    evaluation = client.get(f"/research/{session_id}/evaluation").json()
    assert "passed" in evaluation
    assert {b["name"] for b in evaluation["benchmarks"]} == {
        "claim_support", "high_quality_sources", "limitations_surfaced"
    }


async def test_metrics_without_report_409(client, repo):
    session_id = await repo.create_session("bare")
    assert client.get(f"/research/{session_id}/metrics").status_code == 409


def test_metrics_unknown_session_404(client):
    assert client.get("/research/nope/metrics").status_code == 404


def test_progress_feed_records_pipeline_events(client):
    session_id = client.post("/research", json={"query": "compare A, B, C"}).json()["id"]
    prog = client.get(f"/research/{session_id}/progress").json()
    assert prog["status"] == "completed"
    messages = [e["message"] for e in prog["events"]]
    # The feed captures granular steps from queue through report.
    assert any("Research started" in m for m in messages)
    assert any("Researched:" in m for m in messages)
    assert any("Report ready" in m for m in messages)
    # Events are ordered by sequence.
    seqs = [e["seq"] for e in prog["events"]]
    assert seqs == sorted(seqs)


def test_progress_unknown_session_404(client):
    assert client.get("/research/nope/progress").status_code == 404


def test_get_unknown_session_404(client):
    assert client.get("/research/does-not-exist").status_code == 404


def test_create_rejects_empty_query(client):
    assert client.post("/research", json={"query": ""}).status_code == 422


def test_refine_rejects_empty_instruction(client):
    created = client.post("/research", json={"query": "compare A, B, C"}).json()
    resp = client.post(
        f"/research/{created['id']}/refine", json={"instruction": ""}
    )
    assert resp.status_code == 422
