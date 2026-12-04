"""Immutable Kosmos effort levels and their provisional execution policies."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType

from kosmos.core.exceptions import UnsupportedEffortLevelError


class EffortLevel(str, Enum):
    """Kosmos-owned effort levels, independent of provider-specific controls."""

    INSTANT = "instant"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXPERT = "expert"
    AUTO = "auto"


@dataclass(frozen=True, slots=True)
class EffortStrategy:
    """Measured execution strategy resolved for one effort policy and context budget."""

    level: EffortLevel
    thinking: bool
    planning: str
    routing: str
    retrieval: str
    verification: str
    context_max_characters: int
    context_response_reserve_characters: int
    context_max_tokens: int
    context_response_reserve_tokens: int
    max_inferences: int
    max_tool_calls: int
    max_tool_corrections: int
    deadline_seconds: float
    streaming_enabled: bool
    inference_budget_scope: str = "turn"


@dataclass(frozen=True, slots=True)
class EffortPolicy:
    """Trusted immutable limits for one supported effort level."""

    level: EffortLevel
    thinking: bool
    tools_enabled: bool
    max_inferences: int
    max_tool_calls: int
    deadline_seconds: float
    streaming_enabled: bool = True
    max_tool_corrections: int = 1

    def __post_init__(self) -> None:
        if not isinstance(self.level, EffortLevel):
            raise TypeError("level must be an EffortLevel")
        if not isinstance(self.thinking, bool):
            raise TypeError("thinking must be a boolean")
        if not isinstance(self.tools_enabled, bool):
            raise TypeError("tools_enabled must be a boolean")
        if not isinstance(self.streaming_enabled, bool):
            raise TypeError("streaming_enabled must be a boolean")

        for field_name in ("max_inferences", "max_tool_calls", "max_tool_corrections"):
            value = getattr(self, field_name)

            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{field_name} must be an integer")
            if value < 0:
                raise ValueError(f"{field_name} must not be negative")

        if self.max_inferences < 1:
            raise ValueError("max_inferences must be greater than zero")
        if not self.tools_enabled and self.max_tool_calls:
            raise ValueError("disabled tool calling requires a zero tool-call limit")
        if self.tools_enabled and self.max_tool_calls < 1:
            raise ValueError("enabled tool calling requires a positive tool-call limit")
        if isinstance(self.deadline_seconds, bool) or not isinstance(
            self.deadline_seconds, int | float
        ):
            raise TypeError("deadline_seconds must be a number")
        if not math.isfinite(self.deadline_seconds) or self.deadline_seconds <= 0:
            raise ValueError("deadline_seconds must be finite and greater than zero")


def default_effort_policies() -> Mapping[EffortLevel, EffortPolicy]:
    """Return the immutable provisional policies for functional effort levels."""

    policies = {
        EffortLevel.INSTANT: EffortPolicy(EffortLevel.INSTANT, False, False, 1, 0, 30),
        EffortLevel.LOW: EffortPolicy(EffortLevel.LOW, False, True, 3, 2, 60),
        EffortLevel.MEDIUM: EffortPolicy(EffortLevel.MEDIUM, True, True, 5, 4, 120),
        EffortLevel.HIGH: EffortPolicy(EffortLevel.HIGH, True, True, 8, 8, 240),
    }
    return MappingProxyType(policies)


def build_effort_strategy(
    policy: EffortPolicy,
    *,
    context_max_characters: int,
    context_response_reserve_characters: int,
    context_max_tokens: int,
    context_response_reserve_tokens: int,
    routing_requested: bool,
    tools_requested: bool,
) -> EffortStrategy:
    """Resolve observable strategy choices without changing permissions or defaults."""

    if (
        min(
            context_max_characters,
            context_response_reserve_characters,
            context_max_tokens,
            context_response_reserve_tokens,
        )
        < 0
    ):
        raise ValueError("context strategy budgets must not be negative")
    return EffortStrategy(
        level=policy.level,
        thinking=policy.thinking,
        planning="bounded_tool_loop" if tools_requested else "direct_response",
        routing="requested_bounded" if routing_requested else "not_requested",
        retrieval="not_implemented",
        verification="deterministic_tool_results" if tools_requested else "provider_response",
        context_max_characters=context_max_characters,
        context_response_reserve_characters=context_response_reserve_characters,
        context_max_tokens=context_max_tokens,
        context_response_reserve_tokens=context_response_reserve_tokens,
        max_inferences=policy.max_inferences,
        max_tool_calls=policy.max_tool_calls,
        max_tool_corrections=policy.max_tool_corrections,
        deadline_seconds=policy.deadline_seconds,
        streaming_enabled=policy.streaming_enabled,
    )


def resolve_effort_policy(
    level: EffortLevel,
    policies: Mapping[EffortLevel, EffortPolicy],
) -> EffortPolicy:
    """Resolve a supported level without silently substituting reserved levels."""

    if not isinstance(level, EffortLevel):
        raise TypeError("effort must be an EffortLevel")
    if level in {EffortLevel.EXPERT, EffortLevel.AUTO}:
        raise UnsupportedEffortLevelError(f"effort level {level.value!r} is not supported")

    try:
        return policies[level]
    except KeyError:
        raise UnsupportedEffortLevelError(
            f"effort level {level.value!r} has no configured policy"
        ) from None
