"""GeminiClient: JSON parsing (happy) + retry on 429 (transient)."""
from __future__ import annotations

import httpx
import pytest

from app.llm.client import LLMError
from app.llm.gemini_client import GeminiClient
from app.models.plan import Plan

_VALID_PLAN_JSON = (
    '{"title":"t","output_mode":"standard","objectives":[],'
    '"subquestions":["a","b","c"],"source_preferences":[]}'
)


def _candidate(text: str) -> dict:
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


def _make_client(handler, settings) -> GeminiClient:
    transport = httpx.MockTransport(handler)
    http = httpx.AsyncClient(transport=transport)
    return GeminiClient(http_client=http, settings=settings)


async def test_complete_json_parses(test_settings):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("x-goog-api-key") is not None  # key in header, not URL
        body = request.read()
        assert b"responseMimeType" in body  # JSON mode requested
        return httpx.Response(200, json=_candidate(_VALID_PLAN_JSON))

    client = _make_client(handler, test_settings)
    plan = await client.complete_json(system="s", user="u", schema=Plan)
    await client.aclose()
    assert isinstance(plan, Plan)
    assert plan.subquestions == ["a", "b", "c"]


async def test_complete_text_returns_candidate_text(test_settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_candidate("hello world"))

    client = _make_client(handler, test_settings)
    out = await client.complete_text(system="s", user="u")
    await client.aclose()
    assert out == "hello world"


async def test_retries_on_429_then_succeeds(test_settings):
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, json={})
        return httpx.Response(200, json=_candidate("ok"))

    client = _make_client(handler, test_settings)
    out = await client.complete_text(system="s", user="u")
    await client.aclose()
    assert out == "ok"
    assert calls["n"] == 2  # one 429, one success


async def test_persistent_error_raises_llm_error(test_settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={})

    client = _make_client(handler, test_settings)
    with pytest.raises(LLMError):
        await client.complete_text(system="s", user="u")
    await client.aclose()
