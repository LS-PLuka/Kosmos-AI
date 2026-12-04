"""Simulated comparative checks for the Stage 02B.5 effort strategies."""

from kosmos.core.orchestration import (
    EffortLevel,
    build_effort_strategy,
    default_effort_policies,
)
from kosmos.core.orchestration.context import OrchestrationContextPolicy


def test_all_supported_efforts_share_context_and_turn_budget_contract() -> None:
    context = OrchestrationContextPolicy()
    strategies = tuple(
        build_effort_strategy(
            policy,
            context_max_characters=context.max_context_characters,
            context_response_reserve_characters=context.response_reserve_characters,
            context_max_tokens=context.max_context_tokens,
            context_response_reserve_tokens=context.response_reserve_tokens,
            routing_requested=True,
            tools_requested=True,
        )
        for policy in default_effort_policies().values()
    )

    assert tuple(strategy.level for strategy in strategies) == (
        EffortLevel.INSTANT,
        EffortLevel.LOW,
        EffortLevel.MEDIUM,
        EffortLevel.HIGH,
    )
    assert {strategy.inference_budget_scope for strategy in strategies} == {"turn"}
    assert {
        (
            strategy.context_max_characters,
            strategy.context_response_reserve_characters,
            strategy.context_max_tokens,
            strategy.context_response_reserve_tokens,
        )
        for strategy in strategies
    } == {(12_000, 2_000, 4_096, 1_024)}
    assert all(strategy.retrieval == "not_implemented" for strategy in strategies)
