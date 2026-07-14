"""Google Gemini LLM client — a free cloud alternative that runs anywhere.

Implements the same public surface as `LLMClient`/`OllamaClient` (`complete_text`,
`complete_json`) so it drops into the provider factory with no changes elsewhere.
Unlike Ollama, Gemini is a hosted API, so it works in cloud deployments where a
local model server can't run.

Uses the Generative Language REST API via httpx (matching our other clients) and
Gemini's native JSON mode (`responseMimeType: application/json`) for structured
output. Requires a `GEMINI_API_KEY` (free from Google AI Studio); the key is sent
as a header, never in the URL.
"""
from __future__ import annotations

import logging
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from ..config import Settings, get_settings
from .client import LLMError, LLMParseError, _extract_json

logger = logging.getLogger("athena.llm.gemini")

T = TypeVar("T", bound=BaseModel)


class _RetryableStatus(Exception):
    """A transient HTTP status (429/503) worth a backoff-and-retry."""


_RETRYABLE = (httpx.TimeoutException, httpx.ConnectError, _RetryableStatus)


class GeminiClient:
    """Async client over Google's Generative Language `generateContent` API."""

    def __init__(
        self,
        http_client: httpx.AsyncClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._http = http_client
        self._owns_http = http_client is None

    async def _client(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds)
        return self._http

    async def aclose(self) -> None:
        if self._owns_http and self._http is not None:
            await self._http.aclose()
            self._http = None

    async def complete_text(self, *, system: str, user: str, max_tokens: int = 2000) -> str:
        """Return the model's plain-text output for a single-turn prompt."""
        return await self._generate(system=system, user=user, json_mode=False)

    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        schema: type[T],
        max_tokens: int = 2000,
    ) -> T:
        """Return the model's output parsed+validated into `schema`.

        JSON mode guarantees syntactically valid JSON but not that it matches our
        schema, so we still retry-and-reprompt on a validation failure.
        """
        last_error: LLMParseError | None = None
        for attempt in range(self.settings.llm_max_parse_retries + 1):
            raw = await self._generate(system=system, user=user, json_mode=True)
            try:
                return schema.model_validate_json(_extract_json(raw))
            except (ValidationError, ValueError) as exc:
                last_error = LLMParseError(f"{schema.__name__} validation failed: {exc}")
                logger.warning(
                    "Gemini output failed %s validation (attempt %d/%d)",
                    schema.__name__,
                    attempt + 1,
                    self.settings.llm_max_parse_retries + 1,
                )
        assert last_error is not None  # loop runs at least once
        raise last_error

    async def _generate(self, *, system: str, user: str, json_mode: bool) -> str:
        """Make one retried `generateContent` call and return the text."""

        @retry(
            reraise=True,
            stop=stop_after_attempt(self.settings.llm_max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=30),
            retry=retry_if_exception_type(_RETRYABLE),
        )
        async def _call() -> str:
            client = await self._client()
            payload: dict = {
                "system_instruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
            }
            if json_mode:
                payload["generationConfig"] = {"responseMimeType": "application/json"}
            url = (
                f"{self.settings.gemini_base_url}/v1beta/models/"
                f"{self.settings.gemini_model}:generateContent"
            )
            response = await client.post(
                url,
                json=payload,
                headers={"x-goog-api-key": self.settings.gemini_api_key},
            )
            if response.status_code in (429, 503):
                raise _RetryableStatus(f"Gemini transient error {response.status_code}")
            response.raise_for_status()
            return _extract_candidate_text(response.json())

        try:
            return await _call()
        except _RETRYABLE as exc:  # retries exhausted
            raise LLMError(f"Gemini call failed after retries: {exc}") from exc
        except httpx.HTTPStatusError as exc:
            raise LLMError(f"Gemini call failed: {exc}") from exc


def _extract_candidate_text(data: dict) -> str:
    """Pull the text out of a generateContent response, tolerating shape drift."""
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = candidates[0].get("content", {}).get("parts") or []
    return "".join(part.get("text", "") for part in parts)
