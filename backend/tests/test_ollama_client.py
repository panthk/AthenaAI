"""OllamaClient: JSON parsing (happy) + connection failure (retryable -> LLMError)."""
from __future__ import annotations

import httpx
import pytest

from app.llm.client import LLMError
from app.llm.ollama_client import OllamaClient
from app.models.plan import Plan

_VALID_PLAN_JSON = (
    '{"title":"t","output_mode":"standard","objectives":[],'
    '"subquestions":["a","b","c"],"source_preferences":[]}'
)


def _make_client(handler, settings) -> OllamaClient:
    transport = httpx.MockTransport(handler)
    http = httpx.AsyncClient(transport=transport)
    return OllamaClient(http_client=http, settings=settings)


async def test_complete_json_parses(test_settings):
    def handler(request: httpx.Request) -> httpx.Response:
        body = request.read()
        assert b'"format":"json"' in body
        return httpx.Response(200, json={"message": {"content": _VALID_PLAN_JSON}})

    client = _make_client(handler, test_settings)
    plan = await client.complete_json(system="s", user="u", schema=Plan)
    await client.aclose()
    assert isinstance(plan, Plan)
    assert plan.subquestions == ["a", "b", "c"]


async def test_complete_text_returns_message_content(test_settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"message": {"content": "hello"}})

    client = _make_client(handler, test_settings)
    out = await client.complete_text(system="s", user="u")
    await client.aclose()
    assert out == "hello"


async def test_connection_failure_raises_llm_error(test_settings):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no server", request=request)

    client = _make_client(handler, test_settings)
    with pytest.raises(LLMError):
        await client.complete_text(system="s", user="u")
    await client.aclose()
