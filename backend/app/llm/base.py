"""The structural LLM interface the agents depend on.

Both `LLMClient` (Anthropic) and `OllamaClient` satisfy this Protocol, as do the
test fakes. Defining it here (rather than in the orchestration graph) lets agents
type against it without importing the graph, avoiding a circular import.
"""
from __future__ import annotations

from typing import Protocol, TypeVar

from pydantic import BaseModel

_T = TypeVar("_T", bound=BaseModel)


class LLMBackend(Protocol):
    """The subset of the LLM client surface every agent uses."""

    async def complete_text(self, *, system: str, user: str, max_tokens: int = ...) -> str: ...

    async def complete_json(
        self, *, system: str, user: str, schema: type[_T], max_tokens: int = ...
    ) -> _T: ...
