"""Stage 02B.2 context classification, estimation, and profile regressions."""

import asyncio

import pytest
from tests.fakes.llm_provider import FakeLLMProvider

from kosmos.core.exceptions import ContextLimitExceededError
from kosmos.core.orchestration import CoreOrchestrator, OrchestrationContextPolicy
from kosmos.intelligence import (
    ContextCategory,
    ContextProfile,
    ContextTrust,
    TokenCountMethod,
    estimate_tokens,
)
from kosmos.intelligence.conversation import ContextPolicy
from kosmos.intelligence.models import InferenceMetrics, InferenceResponse, Message, MessageRole


def test_estimator_labels_multilingual_and_technical_content_as_inexact() -> None:
    estimate = estimate_tokens("Olá 世界 api/v1/items user_id UUID-7f3a")

    assert estimate.tokens > 0
    assert estimate.method is TokenCountMethod.CONSERVATIVE_ESTIMATE_V1
    assert estimate.exact is False
    assert "tokenizer unavailable" in estimate.limitation


def test_token_budget_omits_only_a_complete_oldest_turn() -> None:
    policy = ContextPolicy(
        max_history_turns=3,
        max_context_characters=20_000,
        max_context_tokens=100,
        response_reserve_tokens=20,
    )
    history = (
        Message(MessageRole.USER, "primeiro " * 20),
        Message(MessageRole.ASSISTANT, "resposta " * 20),
        Message(MessageRole.USER, "segundo"),
        Message(MessageRole.ASSISTANT, "confirmado"),
    )

    selection = policy.select_with_metrics(
        system_instruction="regra",
        history=history,
        current_message=Message(MessageRole.USER, "agora"),
    )

    assert selection.metrics.selected_history_turns == 1
    assert selection.metrics.omitted_history_turns == 1
    assert [message.content for message in selection.messages[-3:]] == [
        "segundo",
        "confirmado",
        "agora",
    ]


def test_required_content_over_estimated_token_budget_fails_without_truncation() -> None:
    policy = ContextPolicy(
        max_context_characters=20_000,
        max_context_tokens=40,
        response_reserve_tokens=10,
    )

    with pytest.raises(ContextLimitExceededError, match="estimated token budget"):
        policy.select(
            system_instruction="mandatory-policy " * 20,
            history=(),
            current_message=Message(MessageRole.USER, "current-request"),
        )


def test_specialized_profile_excludes_conversational_personality() -> None:
    provider = FakeLLMProvider(response=InferenceResponse("model", "done"))
    orchestrator = CoreOrchestrator(provider)
    session = orchestrator.create_session(
        profile=ContextProfile.SPECIALIZED_INTERNAL,
        task_instruction="Extract one validated identifier and return JSON.",
    )

    result = asyncio.run(orchestrator.generate(session.session_id, "ABC-42", model="model"))

    instruction = provider.requests[0].messages[0].content
    assert instruction.startswith("Extract one validated identifier")
    assert "Sou o Kosmos" not in instruction
    assert result.metrics.context.conversation is not None
    assert result.metrics.context.conversation.profile is ContextProfile.SPECIALIZED_INTERNAL
    assert result.metrics.context.requests[0].profile is ContextProfile.SPECIALIZED_INTERNAL


def test_metrics_expose_categories_trust_budget_and_reserve() -> None:
    policy = OrchestrationContextPolicy()
    messages = (
        Message(MessageRole.SYSTEM, "trusted"),
        Message(MessageRole.USER, "untrusted request"),
    )

    _, metrics = policy.fit_text_messages(messages)
    categories = {item.category: item for item in metrics.categories}

    assert metrics.token_budget == 3_072
    assert metrics.response_reserve_tokens == 1_024
    assert metrics.estimated_input_tokens is not None
    assert metrics.token_count_exact is False
    assert 0 < metrics.character_budget_utilization < 1
    assert 0 < metrics.estimated_token_budget_utilization < 1
    assert categories[ContextCategory.MANDATORY_INSTRUCTION].trust is ContextTrust.TRUSTED_POLICY
    assert categories[ContextCategory.CURRENT_REQUEST].trust is ContextTrust.UNTRUSTED_DATA


def test_policy_tracks_configured_context_window_with_explicit_reserve() -> None:
    policy = OrchestrationContextPolicy.for_context_window(2_048)

    assert policy.max_context_tokens == 2_048
    assert policy.response_reserve_tokens == 512


def test_provider_reported_usage_remains_distinct_from_preventive_estimate() -> None:
    provider = FakeLLMProvider(
        response=InferenceResponse(
            "model",
            "done",
            InferenceMetrics(prompt_eval_count=321),
        )
    )
    orchestrator = CoreOrchestrator(provider)
    session = orchestrator.create_session()

    result = asyncio.run(orchestrator.generate(session.session_id, "request", model="model"))
    request_metrics = result.metrics.context.requests[0]

    assert request_metrics.estimated_input_tokens is not None
    assert request_metrics.provider_reported_input_tokens == 321
    assert request_metrics.token_count_method is TokenCountMethod.CONSERVATIVE_ESTIMATE_V1
    assert result.metrics.inference_metrics[0].prompt_eval_count == 321
