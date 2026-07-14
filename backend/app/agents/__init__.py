"""Agent stages. Each has one clear job and typed input/output (PRD §17)."""
from .critic import critique_evidence
from .planner import plan_research
from .refine import refine_report
from .report import ReportValidationError, enforce_contradictions_surfaced, generate_report
from .researcher import research_all, research_subquestion

__all__ = [
    "plan_research",
    "research_all",
    "research_subquestion",
    "critique_evidence",
    "generate_report",
    "enforce_contradictions_surfaced",
    "ReportValidationError",
    "refine_report",
]
