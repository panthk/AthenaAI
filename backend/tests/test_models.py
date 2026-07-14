"""Contract-model validation: happy path + schema-violation rejection."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models.enums import Confidence, OutputMode
from app.models.plan import Plan
from app.models.research import Finding


def test_plan_valid():
    plan = Plan(
        title="t",
        output_mode=OutputMode.comparison,
        subquestions=["a", "b", "c"],
    )
    assert plan.output_mode is OutputMode.comparison
    assert len(plan.subquestions) == 3


def test_plan_rejects_too_few_subquestions():
    with pytest.raises(ValidationError):
        Plan(title="t", output_mode=OutputMode.brief, subquestions=["a", "b"])


def test_plan_rejects_too_many_subquestions():
    with pytest.raises(ValidationError):
        Plan(
            title="t",
            output_mode=OutputMode.brief,
            subquestions=[f"q{i}" for i in range(7)],
        )


def test_plan_strips_blank_subquestions_then_revalidates():
    # Three real + blanks is fine; blanks are dropped.
    plan = Plan(
        title="t",
        output_mode=OutputMode.standard,
        subquestions=["a", " ", "b", "", "c"],
    )
    assert plan.subquestions == ["a", "b", "c"]

    # Blanks that drop the count below 3 must fail.
    with pytest.raises(ValidationError):
        Plan(title="t", output_mode=OutputMode.standard, subquestions=["a", " ", "b"])


def test_plan_rejects_invalid_output_mode():
    with pytest.raises(ValidationError):
        Plan(title="t", output_mode="somehow", subquestions=["a", "b", "c"])


def test_finding_confidence_is_enum():
    finding = Finding(claim="x", confidence="High")
    assert finding.confidence is Confidence.high
    with pytest.raises(ValidationError):
        Finding(claim="x", confidence="very high")
