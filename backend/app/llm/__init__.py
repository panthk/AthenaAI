"""LLM access layer. Backend-only; the frontend never calls the LLM directly."""
from ..config import Settings, get_settings
from .base import LLMBackend
from .client import LLMClient, LLMError, LLMParseError, as_untrusted_data
from .gemini_client import GeminiClient
from .ollama_client import OllamaClient

# Providers a user may pick from the UI. Anthropic is implemented but
# intentionally excluded here (shown as "coming soon" in the UI, rejected by the
# API) — the API validates a requested provider against this set.
SELECTABLE_PROVIDERS: tuple[str, ...] = ("ollama", "gemini")

__all__ = [
    "LLMBackend",
    "LLMClient",
    "OllamaClient",
    "GeminiClient",
    "LLMError",
    "LLMParseError",
    "as_untrusted_data",
    "get_llm_client",
    "SELECTABLE_PROVIDERS",
]


def get_llm_client(settings: Settings | None = None, provider: str | None = None):
    """Return an LLM client for `provider` (defaults to the configured one).

    - "ollama": free local model server.
    - "gemini": free hosted Google API.
    - anything else (incl. "anthropic"): the Anthropic client.
    """
    settings = settings or get_settings()
    resolved = provider or settings.llm_provider
    if resolved == "ollama":
        return OllamaClient(settings=settings)
    if resolved == "gemini":
        return GeminiClient(settings=settings)
    return LLMClient(settings=settings)
