"""Tests for immutable effort policies and explicit reserved levels."""

import math
from dataclasses import FrozenInstanceError

import pytest

from kosmos.core.exceptions import UnsupportedEffortLevelError
from kosmos.core.orchestration import (
    EffortLevel,
    EffortPolicy,
    build_effort_strategy,
    default_effort_policies,
)
from kosmos.core.orchestration.effort import resolve_effort_policy


def test_default_effort_policies_match_provisional_limits() -> None:
    policies = default_effort_policies()

    assert policies[EffortLevel.INSTANT] == EffortPolicy(
        EffortLevel.INSTANT, False, False, 1, 0, 30
    )
    assert policies[EffortLevel.LOW] == EffortPolicy(EffortLevel.LOW, False, True, 3, 2, 60)
    assert policies[EffortLevel.MEDIUM] == EffortPolicy(EffortLevel.MEDIUM, True, True, 5, 4, 120)
    assert policies[EffortLevel.HIGH] == EffortPolicy(EffortLevel.HIGH, True, True, 8, 8, 240)


@pytest.mark.parametrize("level", [EffortLevel.EXPERT, EffortLevel.AUTO])
def test_reserved_effort_levels_are_explicitly_unsupported(level: EffortLevel) -> None:
    with pytest.raises(UnsupportedEffortLevelError):
        resolve_effort_policy(level, default_effort_policies())


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("max_inferences", True, TypeError),
        ("max_inferences", 0, ValueError),
        ("max_tool_calls", -1, ValueError),
        ("deadline_seconds", math.inf, ValueError),
        ("deadline_seconds", 0, ValueError),
    ],
)
def test_effort_policy_rejects_invalid_limits(
    field: str,
    value: object,
    error: type[Exception],
) -> None:
    values = {
        "level": EffortLevel.LOW,
        "thinking": False,
        "tools_enabled": True,
        "max_inferences": 3,
        "max_tool_calls": 2,
        "deadline_seconds": 60,
    }
    values[field] = value

    with pytest.raises(error):
        EffortPolicy(**values)


def test_disabled_tools_require_zero_budget() -> None:
    with pytest.raises(ValueError, match="zero tool-call"):
        EffortPolicy(EffortLevel.INSTANT, False, False, 1, 1, 30)


def test_effort_policy_is_immutable() -> None:
    policy = default_effort_policies()[EffortLevel.LOW]

    with pytest.raises(FrozenInstanceError):
        policy.thinking = True


def test_strategy_exposes_coordinated_budgets_without_changing_policy() -> None:
    strategy = build_effort_strategy(
        default_effort_policies()[EffortLevel.MEDIUM],
        context_max_characters=12_000,
        context_response_reserve_characters=2_000,
        context_max_tokens=4_096,
        context_response_reserve_tokens=1_024,
        routing_requested=True,
        tools_requested=True,
    )

    assert strategy.planning == "bounded_tool_loop"
    assert strategy.routing == "requested_bounded"
    assert strategy.verification == "deterministic_tool_results"
    assert strategy.inference_budget_scope == "turn"
    assert strategy.max_inferences == 5
