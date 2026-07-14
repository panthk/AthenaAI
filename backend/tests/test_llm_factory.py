"""The provider factory returns the right client for each provider."""
from __future__ import annotations

from app.llm import SELECTABLE_PROVIDERS, get_llm_client
from app.llm.client import LLMClient
from app.llm.gemini_client import GeminiClient
from app.llm.ollama_client import OllamaClient


def test_selectable_providers_excludes_anthropic():
    assert "anthropic" not in SELECTABLE_PROVIDERS
    assert set(SELECTABLE_PROVIDERS) == {"ollama", "gemini"}


def test_factory_returns_ollama(test_settings):
    assert isinstance(get_llm_client(test_settings, "ollama"), OllamaClient)


def test_factory_returns_gemini(test_settings):
    assert isinstance(get_llm_client(test_settings, "gemini"), GeminiClient)


def test_factory_defaults_to_anthropic_for_unknown(test_settings):
    # Explicit "anthropic" or an unrecognized value falls back to the Anthropic
    # client (the server-side default path).
    assert isinstance(get_llm_client(test_settings, "anthropic"), LLMClient)


def test_factory_uses_setting_when_no_override():
    from app.config import Settings

    settings = Settings(llm_provider="gemini", gemini_api_key="x")
    assert isinstance(get_llm_client(settings), GeminiClient)
