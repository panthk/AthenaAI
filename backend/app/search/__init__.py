"""Web search + retrieval layer."""
from .client import SearchClient, SearchResult, dedupe_results

__all__ = ["SearchClient", "SearchResult", "dedupe_results"]
