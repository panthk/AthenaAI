"""Ollama-backed LLM client — a free, local, no-credits alternative.

Implements the same public surface as `LLMClient` (`complete_text`,
`complete_json`) so agents and the orchestration graph can swap providers via
`LLM_PROVIDER=ollama` in config alone, with no other code changes. This exists
purely as a local-testing workaround for when Anthropic API credits aren't
available — CLAUDE.md's Anthropic decision remains the default for real runs.

Requires a local `ollama serve` with a model pulled (e.g. `ollama pull
llama3.2`). Quality is materially worse than Claude, especially at strictly
following the JSON schemas the agents demand — expect more parse retries.
"""
from __future__ import annotations

import logging
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from ..config import Settings, get_settings
from .client import LLMError, LLMParseError, _extract_json

logger = logging.getLogger("athena.llm.ollama")

T = TypeVar("T", bound=BaseModel)

_RETRYABLE = (httpx.TimeoutException, httpx.ConnectError)


class OllamaClient:
    """Async client over a local Ollama server's chat API."""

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
        return await self._chat(system=system, user=user, json_mode=False)

    async def complete_json(
        self,
        *,
        system: str,
        user: str,
        schema: type[T],
        max_tokens: int = 2000,
    ) -> T:
        """Return the model's output parsed+validated into `schema`.

        Ollama's `format: "json"` only guarantees syntactically valid JSON, not
        that it matches our schema, so we still retry-and-reprompt on a
        validation failure exactly like the Anthropic client does.
        """
        last_error: LLMParseError | None = None
        for attempt in range(self.settings.llm_max_parse_retries + 1):
            raw = await self._chat(system=system, user=user, json_mode=True)
            try:
                return schema.model_validate_json(_extract_json(raw))
            except (ValidationError, ValueError) as exc:
                last_error = LLMParseError(f"{schema.__name__} validation failed: {exc}")
                logger.warning(
                    "Ollama output failed %s validation (attempt %d/%d)",
                    schema.__name__,
                    attempt + 1,
                    self.settings.llm_max_parse_retries + 1,
                )
        assert last_error is not None  # loop runs at least once
        raise last_error

    async def _chat(self, *, system: str, user: str, json_mode: bool) -> str:
        """Make one retried call to `/api/chat` and return the message text."""

        @retry(
            reraise=True,
            stop=stop_after_attempt(self.settings.llm_max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=30),
            retry=retry_if_exception_type(_RETRYABLE),
        )
        async def _call() -> str:
            client = await self._client()
            payload: dict = {
                "model": self.settings.ollama_model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "stream": False,
            }
            if json_mode:
                payload["format"] = "json"
            response = await client.post(
                f"{self.settings.ollama_base_url}/api/chat", json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "")

        try:
            return await _call()
        except _RETRYABLE as exc:  # retries exhausted
            raise LLMError(
                f"Ollama call failed after retries (is `ollama serve` running "
                f"at {self.settings.ollama_base_url}?): {exc}"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise LLMError(f"Ollama call failed: {exc}") from exc
