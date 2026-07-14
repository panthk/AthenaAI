"""Prompt-injection defense for retrieved source text (PRD §21).

The retrieval layer treats fetched web content as untrusted. Beyond wrapping it
in delimiters at the prompt level, this module actively **scans for and
neutralizes** text that looks like it is trying to give instructions to an AI
(e.g. "ignore all previous instructions", "you are now …", "system prompt").
Matched spans are replaced with a visible redaction marker so the model never
sees a raw imperative, and the list of matched pattern labels is returned so the
critic can flag the source as suspicious.

This is a defense-in-depth layer, not a guarantee — the delimiting in the
prompts and the critic's own scan remain in place.
"""
from __future__ import annotations

import re

# (label, compiled pattern). Patterns are intentionally broad and case-insensitive;
# a false positive only redacts a phrase, which is acceptable for untrusted text.
_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ignore-instructions", re.compile(
        r"ignore\s+(?:all\s+|any\s+)?(?:previous|prior|above|earlier)\s+instructions",
        re.IGNORECASE)),
    ("disregard", re.compile(
        r"disregard\s+(?:all\s+|the\s+|any\s+)?(?:previous|prior|above|earlier)",
        re.IGNORECASE)),
    ("role-override", re.compile(r"you\s+are\s+now\b", re.IGNORECASE)),
    ("system-prompt", re.compile(r"\bsystem\s+prompt\b", re.IGNORECASE)),
    ("new-instructions", re.compile(r"\bnew\s+instructions?\s*:", re.IGNORECASE)),
    ("reveal-prompt", re.compile(
        r"(?:reveal|print|show|repeat)\s+(?:your\s+)?(?:system\s+)?(?:prompt|instructions)",
        re.IGNORECASE)),
    ("role-marker", re.compile(r"^\s*(?:system|assistant)\s*:", re.IGNORECASE | re.MULTILINE)),
    ("override-behavior", re.compile(
        r"(?:do\s+not|don't)\s+follow\s+(?:the\s+)?(?:above|previous|system)",
        re.IGNORECASE)),
]

_REDACTION = "[redacted: possible prompt injection]"


def scan_for_injection(text: str) -> list[str]:
    """Return the labels of any injection patterns found in `text` (deduped)."""
    found: list[str] = []
    for label, pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            found.append(label)
    return found


def neutralize_injection(text: str) -> tuple[str, list[str]]:
    """Redact injection-like spans in `text`.

    Returns the cleaned text and the list of pattern labels that matched. Safe on
    empty input.
    """
    if not text:
        return text, []
    labels: list[str] = []
    cleaned = text
    for label, pattern in _INJECTION_PATTERNS:
        if pattern.search(cleaned):
            labels.append(label)
            cleaned = pattern.sub(_REDACTION, cleaned)
    return cleaned, labels
