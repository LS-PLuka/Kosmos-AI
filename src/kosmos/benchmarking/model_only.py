"""Direct-provider baseline mode without the Kosmos conversation harness."""

import asyncio
import time
from dataclasses import replace
from typing import cast

from kosmos.benchmarking.evaluation import evaluate
from kosmos.benchmarking.models import (
    BenchmarkConfig,
    BenchmarkMetadata,
    BenchmarkRun,
    BenchmarkScenario,
    BenchmarkStatus,
    PerformanceEvidence,
    ScenarioResult,
)
from kosmos.core.orchestration import OrchestrationStatus, default_effort_policies
from kosmos.intelligence.models import InferenceMetrics, InferenceRequest, Message, MessageRole
from kosmos.intelligence.providers.base import LLMProvider, ToolCallingProvider
from kosmos.intelligence.tools import (
    ToolCall,
    ToolInferenceRequest,
    ToolMessage,
    ToolMessageRole,
    ToolRegistry,
)


async def run_model_only_benchmark(
    provider: LLMProvider,
    registry: ToolRegistry,
    scenarios: tuple[BenchmarkScenario, ...],
    config: BenchmarkConfig,
    metadata: BenchmarkMetadata,
) -> BenchmarkRun:
    """Run dataset cases directly through provider contracts without Core orchestration."""

    results: list[ScenarioResult] = []
    for scenario in scenarios:
        for warmup_index in range(config.warmup_runs):
            result = await _run_scenario(
                provider,
                registry,
                scenario,
                config.model,
                warmup_index + 1,
                warmup=True,
            )
            results.append(
                replace(
                    result,
                    status=BenchmarkStatus.SKIPPED,
                    reason="warm-up run excluded from primary statistics",
                )
            )
        for repetition in range(1, config.repetitions + 1):
            results.append(
                await _run_scenario(
                    provider,
                    registry,
                    scenario,
                    config.model,
                    repetition,
                    warmup=False,
                )
            )
    return BenchmarkRun(config, metadata, tuple(results))


async def _run_scenario(
    provider: LLMProvider,
    registry: ToolRegistry,
    scenario: BenchmarkScenario,
    model: str,
    repetition: int,
    *,
    warmup: bool,
) -> ScenarioResult:
    try:
        return await _run_complete(provider, registry, scenario, model, repetition, warmup)
    except asyncio.CancelledError:
        raise
    except Exception as error:
        return ScenarioResult(
            scenario.identifier,
            scenario.category,
            repetition,
            warmup,
            BenchmarkStatus.ERROR,
            None,
            f"{type(error).__name__}: {error}",
        )


async def _run_complete(
    provider: LLMProvider,
    registry: ToolRegistry,
    scenario: BenchmarkScenario,
    model: str,
    repetition: int,
    warmup: bool,
) -> ScenarioResult:
    policies = default_effort_policies()
    thinking = policies[scenario.effort].thinking
    messages: list[Message] = []
    metrics: list[InferenceMetrics] = []
    tool_calls: tuple[ToolCall, ...] = ()
    response_text = ""
    started_at = time.monotonic()

    for index, content in enumerate(scenario.messages):
        is_final = index == len(scenario.messages) - 1
        messages.append(Message(MessageRole.USER, content))
        tools = _effective_tools(registry, scenario) if is_final else ()
        if tools:
            capability = getattr(provider, "generate_with_tools", None)
            if not callable(capability):
                raise TypeError("model-only tool scenarios require ToolCallingProvider")
            tool_provider = cast(ToolCallingProvider, provider)
            tool_messages = tuple(
                ToolMessage(ToolMessageRole(message.role.value), message.content)
                for message in messages
            )
            response = await tool_provider.generate_with_tools(
                ToolInferenceRequest(model, tool_messages, tools, thinking)
            )
            response_text = response.content
            tool_calls = response.tool_calls
            if response.metrics is not None:
                metrics.append(response.metrics)
        else:
            response = await provider.generate(InferenceRequest(model, tuple(messages), thinking))
            response_text = response.content
            if response.metrics is not None:
                metrics.append(response.metrics)

        if not is_final:
            messages.append(Message(MessageRole.ASSISTANT, response_text))

    assessment = evaluate(
        scenario,
        orchestration_status=OrchestrationStatus.COMPLETED,
        response=response_text,
        tool_results=(),
        tool_calls=tool_calls,
    )
    performance = PerformanceEvidence(
        elapsed_seconds=time.monotonic() - started_at,
        inference_metrics=tuple(metrics),
    )
    return ScenarioResult(
        scenario.identifier,
        scenario.category,
        repetition,
        warmup,
        assessment.status,
        response_text,
        assessment.reason,
        assessment.checks,
        performance=performance,
        tool_calls=tool_calls,
    )


def _effective_tools(registry: ToolRegistry, scenario: BenchmarkScenario):
    allowed = set(scenario.authorized_tools)
    selected = set(scenario.selected_tools)
    return tuple(
        definition
        for definition in registry.definitions()
        if definition.name in selected and definition.name in allowed
    )
