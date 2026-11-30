"""Bounded voice benchmark execution with explicit evidence provenance."""

from collections.abc import Callable
from dataclasses import replace

from kosmos.benchmarking.models import BenchmarkStatus
from kosmos.benchmarking.voice.models import (
    VoiceBenchmarkConfig,
    VoiceBenchmarkMetadata,
    VoiceBenchmarkRun,
    VoiceExecutionMode,
    VoiceObservation,
    VoiceScenario,
    VoiceScenarioResult,
)

VoiceScenarioExecutor = Callable[[VoiceScenario, VoiceExecutionMode], VoiceObservation]


def run_voice_benchmark(
    scenarios: tuple[VoiceScenario, ...],
    config: VoiceBenchmarkConfig,
    metadata: VoiceBenchmarkMetadata,
    *,
    executor: VoiceScenarioExecutor | None = None,
) -> VoiceBenchmarkRun:
    """Run selected scenarios without opening hardware unless an executor explicitly does so."""

    execute = executor or simulated_executor
    results: list[VoiceScenarioResult] = []
    total = config.warmup_runs + config.repetitions
    for scenario in scenarios:
        for index in range(total):
            warmup = index < config.warmup_runs
            repetition = index - config.warmup_runs + 1 if not warmup else index + 1
            if config.execution_mode not in scenario.supported_modes:
                observation = VoiceObservation(
                    BenchmarkStatus.SKIPPED,
                    f"scenario does not support {config.execution_mode.value}",
                    limitations=("No evidence was collected for this execution mode.",),
                )
            else:
                try:
                    observation = execute(scenario, config.execution_mode)
                except Exception as error:
                    observation = VoiceObservation(
                        BenchmarkStatus.ERROR,
                        f"executor failed with {type(error).__name__}",
                        limitations=(
                            "The exception message is omitted to avoid leaking local data.",
                        ),
                    )
            if warmup:
                observation = replace(
                    observation,
                    status=BenchmarkStatus.SKIPPED,
                    reason="warm-up evidence retained and excluded from evaluated results",
                )
            results.append(
                VoiceScenarioResult(
                    scenario.identifier,
                    scenario.category,
                    repetition,
                    warmup,
                    config.execution_mode,
                    observation.status,
                    observation.reason,
                    observation.metrics,
                    observation.checks,
                    observation.limitations,
                )
            )
    return VoiceBenchmarkRun(config, metadata, tuple(results))


def simulated_executor(scenario: VoiceScenario, mode: VoiceExecutionMode) -> VoiceObservation:
    """Exercise orchestration and reporting only; never claim acoustic evidence."""

    if mode is VoiceExecutionMode.MANUAL_REVIEW or scenario.manual_review:
        return VoiceObservation(
            BenchmarkStatus.MANUAL_REVIEW,
            "subjective or physical evidence requires maintainer review",
            checks=("manual score fields left unassigned",),
            limitations=("No subjective approval was inferred.",),
        )
    if mode is not VoiceExecutionMode.SIMULATED:
        return VoiceObservation(
            BenchmarkStatus.SKIPPED,
            "no live component executor was configured",
            limitations=("Missing local model, fixture, or integrated hardware adapter.",),
        )
    return VoiceObservation(
        BenchmarkStatus.PASS,
        "deterministic simulated pipeline completed",
        metrics={"simulated_operations": 1},
        checks=("result classification", "metrics collection", "privacy-safe reporting"),
        limitations=(
            "Simulation does not validate a microphone, speaker, acoustic quality, or real model.",
        ),
    )
