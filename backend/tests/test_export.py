"""Export: Markdown/PDF renderers (pure) + the download endpoint."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.export import render_markdown, render_pdf
from app.models.enums import Confidence, SourceType
from app.models.report import Report, ReportSection, SectionType
from app.models.sources import MergedSource

_NOW = datetime(2026, 7, 11, 12, 0, tzinfo=timezone.utc)


def _sources() -> list[MergedSource]:
    return [
        MergedSource(
            id="S1",
            title="Example Doc",
            url="https://a.com/1",
            domain="a.com",
            source_type=SourceType.official_docs,
            quality=5,
        )
    ]


def _report() -> Report:
    return Report(
        title="My Report",
        executive_summary="Key finding [S1].",
        sections=[
            ReportSection(
                heading="Details",
                type=SectionType.text,
                confidence=Confidence.high,
                body="A detailed point [S1].",
            )
        ],
        risks_limitations=["one caveat [S1]"],
        next_steps=["do more"],
    )


def test_render_markdown_contains_all_parts():
    md = render_markdown(
        query="what?", report=_report(), sources=_sources(), generated_at=_NOW
    )
    assert "# My Report" in md
    assert "## Executive Summary" in md
    assert "Key finding [S1]." in md  # citation preserved
    assert "## Sources" in md
    assert "[S1]" in md and "https://a.com/1" in md
    assert "2026-07-11" in md  # timestamp


def test_render_pdf_returns_pdf_bytes():
    data = render_pdf(
        query="what?", report=_report(), sources=_sources(), generated_at=_NOW
    )
    assert isinstance(data, bytes)
    assert data[:4] == b"%PDF"


def test_render_pdf_handles_non_latin1_characters():
    report = _report()
    report.sections[0].body = "Smart quotes “hello” and em—dash [S1]."
    # Should not raise despite characters outside Latin-1's directly-encodable set.
    data = render_pdf(query="q", report=report, sources=_sources(), generated_at=_NOW)
    assert data[:4] == b"%PDF"


# --- Endpoint ---

pytest.importorskip("langgraph")

from fastapi.testclient import TestClient  # noqa: E402

from app.api import dependencies, routes  # noqa: E402
from app.config import Settings  # noqa: E402
from app.db.repository import InMemoryRepository  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def export_client(tmp_path, monkeypatch):
    repo = InMemoryRepository()
    dependencies.set_repository(repo)
    settings = Settings(export_dir=str(tmp_path), auto_create_tables=False)
    monkeypatch.setattr(routes, "get_settings", lambda: settings)
    with TestClient(app) as client:
        yield client, repo, tmp_path
    dependencies.set_repository(None)


async def _seed_completed(repo: InMemoryRepository) -> str:
    session_id = await repo.create_session("what?")
    await repo.save_sources(session_id, _sources())
    await repo.save_report(session_id, _report())
    await repo.update_status(session_id, "completed")
    return session_id


async def test_export_markdown_endpoint(export_client):
    client, repo, tmp_path = export_client
    session_id = await _seed_completed(repo)

    resp = client.get(f"/research/{session_id}/export?format=markdown")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/markdown")
    assert "attachment" in resp.headers["content-disposition"]
    assert "# My Report" in resp.text

    # The export was recorded and a file written.
    assert repo.exports == [(session_id, "markdown", str(tmp_path / f"{session_id}.md"))]
    assert (tmp_path / f"{session_id}.md").exists()


async def test_export_pdf_endpoint(export_client):
    client, repo, _ = export_client
    session_id = await _seed_completed(repo)

    resp = client.get(f"/research/{session_id}/export?format=pdf")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert resp.content[:4] == b"%PDF"


def test_export_unknown_session_404(export_client):
    client, _, _ = export_client
    assert client.get("/research/nope/export").status_code == 404


async def test_export_without_report_409(export_client):
    client, repo, _ = export_client
    session_id = await repo.create_session("bare")
    resp = client.get(f"/research/{session_id}/export")
    assert resp.status_code == 409


async def test_export_rejects_bad_format(export_client):
    client, repo, _ = export_client
    session_id = await _seed_completed(repo)
    assert client.get(f"/research/{session_id}/export?format=xml").status_code == 422
