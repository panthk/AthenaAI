"""Search + retrieval client (default provider: Tavily).

Responsibilities:

* run a web search for a query (Tavily REST via httpx);
* sanitize retrieved text against prompt injection (PRD §21);
* deduplicate results by URL.

Every external call has an explicit timeout and error handling — the network is
assumed to fail sometimes (CLAUDE.md). Zero/thin sources is returned as an empty
list; the pipeline decides whether that's a fatal `failed_no_sources` state.
"""
from __future__ import annotations

import logging
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, Field

from ..config import Settings, get_settings
from .sanitize import neutralize_injection

logger = logging.getLogger("athena.search")


class SearchResult(BaseModel):
    """A raw search hit before any LLM interpretation.

    `content` is already injection-sanitized by the retrieval layer; `injection_flags`
    lists any patterns that were neutralized (empty when clean)."""

    title: str
    url: str
    content: str = ""
    published_date: str | None = None
    domain: str = ""
    injection_flags: list[str] = Field(default_factory=list)


def _domain_of(url: str) -> str:
    try:
        netloc = urlparse(url).netloc.lower()
    except ValueError:
        return ""
    return netloc[4:] if netloc.startswith("www.") else netloc


def dedupe_results(results: list[SearchResult]) -> list[SearchResult]:
    """Drop duplicate URLs, preserving first-seen order."""
    seen: set[str] = set()
    unique: list[SearchResult] = []
    for result in results:
        key = result.url.strip()
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(result)
    return unique


class SearchClient:
    """Async client over the search provider + a simple document fetcher."""

    def __init__(
        self,
        http_client: httpx.AsyncClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._http = http_client  # injectable for tests; lazily created otherwise
        self._owns_http = http_client is None

    async def _client(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(timeout=self.settings.search_timeout_seconds)
        return self._http

    async def aclose(self) -> None:
        if self._owns_http and self._http is not None:
            await self._http.aclose()
            self._http = None

    async def search(self, query: str, *, max_results: int | None = None) -> list[SearchResult]:
        """Run one web search and return deduped results.

        Returns an empty list (not an error) when the provider yields nothing;
        the caller decides whether empty is fatal for the overall run.
        """
        max_results = max_results or self.settings.search_max_results
        payload = {
            "api_key": self.settings.tavily_api_key,
            "query": query,
            "max_results": max_results,
            "search_depth": "advanced",
        }
        client = await self._client()
        try:
            response = await client.post(
                f"{self.settings.tavily_base_url}/search", json=payload
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.warning("Search failed for %r: %s", query, exc)
            return []

        data = response.json()
        results: list[SearchResult] = []
        for item in data.get("results", []):
            if not item.get("url"):
                continue
            # Neutralize injection attempts in retrieved text before it reaches
            # any agent (PRD §21 — retrieval layer strips/isolates instructions).
            cleaned, flags = neutralize_injection(item.get("content", "") or "")
            if flags:
                logger.warning(
                    "Neutralized injection patterns %s in source %s", flags, item.get("url")
                )
            results.append(
                SearchResult(
                    title=item.get("title") or item.get("url", ""),
                    url=item.get("url", ""),
                    content=cleaned,
                    published_date=item.get("published_date"),
                    domain=_domain_of(item.get("url", "")),
                    injection_flags=flags,
                )
            )
        return dedupe_results(results)
