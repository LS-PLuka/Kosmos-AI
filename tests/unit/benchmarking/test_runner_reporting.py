"""Network-free runner, metrics, and report tests."""

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest

from kosmos.benchmarking.baseline import load_baseline_scenarios
from kosmos.benchmarking.model_only import run_model_only_benchmark
from kosmos.benchmarking.models import (
    BenchmarkCategory,
    BenchmarkConfig,
    BenchmarkMetadata,
    BenchmarkRun,
    BenchmarkScenario,
    BenchmarkStatus,
    EvaluationMode,
    EvaluationStrategy,
    ExecutionMode,
    ScenarioResult,
)
from kosmos.benchmarking.reporting import export_reports, render_terminal
from kosmos.benchmarking.runner import run_benchmark
from kosmos.benchmarking.scenarios import select_suite
from kosmos.core.orchestration import CoreOrchestrator, EffortLevel
from kosmos.intelligence.models import (
    InferenceChunk,
    InferenceMetrics,
    InferenceRequest,
    InferenceResponse,
)
from kosmos.intelligence.tools import (
    ToolCall,
    ToolInferenceRequest,
    ToolInferenceResponse,
    ToolResult,
    ToolResultStatus,
    create_builtin_registry,
)


@dataclass(slots=True)
class RepeatingProvider:
    requests: list[InferenceRequest] = field(default_factory=list)

    async def generate(self, request: InferenceRequest) -> InferenceResponse:
        self.requests.append(request)
        return InferenceResponse(
            request.model,
            "Completed",
            InferenceMetrics(eval_count=10, eval_duration_ns=1_000_000_000),
        )

    async def stream(self, request: InferenceRequest) -> AsyncIterator[InferenceChunk]:
        self.requests.append(request)
        yield InferenceChunk(
            request.model,
            "Completed",
            True,
            InferenceMetrics(eval_count=10, eval_duration_ns=1_000_000_000),
        )


def _metadata(config: BenchmarkConfig) -> BenchmarkMetadata:
    return BenchmarkMetadata(
        "0.1.0",
        config.model,
        "digest",
        "test",
        ExecutionMode.SIMULATED,
        "3.12",
        "TestOS",
        4096,
        {"low": {"thinking": False}},
        config.repetitions,
        config.warmup_runs,
        "1.0",
        datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_runner_uses_fresh_sessions_and_excludes_identified_warmups() -> None:
    provider = RepeatingProvider()
    orchestrator = CoreOrchestrator(provider)
    scenario = BenchmarkScenario(
        "completion_case",
        BenchmarkCategory.STABILITY,
        "Completion case",
        ("Prompt",),
        EffortLevel.LOW,
        EvaluationStrategy.COMPLETION,
    )
    config = BenchmarkConfig("quick", "test-model", repetitions=2, warmup_runs=1)

    run = asyncio.run(run_benchmark(orchestrator, (scenario,), config, _metadata(config)))

    assert [result.status for result in run.results] == [
        BenchmarkStatus.SKIPPED,
        BenchmarkStatus.PASS,
        BenchmarkStatus.PASS,
    ]
    assert all(len(request.messages) == 2 for request in provider.requests)


def test_streaming_records_first_text_and_provider_metrics() -> None:
    provider = RepeatingProvider()
    orchestrator = CoreOrchestrator(provider)
    scenario = BenchmarkScenario(
        "stream_case",
        BenchmarkCategory.PERFORMANCE,
        "Streaming case",
        ("Prompt",),
        EffortLevel.INSTANT,
        EvaluationStrategy.COMPLETION,
        streaming=True,
    )
    config = BenchmarkConfig("performance", "test-model")

    run = asyncio.run(run_benchmark(orchestrator, (scenario,), config, _metadata(config)))
    performance = run.results[0].performance

    assert performance is not None
    assert performance.first_text_seconds is not None
    assert performance.inference_metrics[0].eval_count == 10


def test_runner_propagates_cancellation() -> None:
    started = asyncio.Event()

    @dataclass(slots=True)
    class BlockingProvider(RepeatingProvider):
        async def generate(self, request: InferenceRequest) -> InferenceResponse:
            self.requests.append(request)
            started.set()
            await asyncio.Event().wait()
            raise AssertionError("unreachable")

    provider = BlockingProvider()
    orchestrator = CoreOrchestrator(provider)
    scenario = BenchmarkScenario(
        "cancel_case",
        BenchmarkCategory.STABILITY,
        "Cancellation case",
        ("Prompt",),
        EffortLevel.LOW,
        EvaluationStrategy.COMPLETION,
    )
    config = BenchmarkConfig("quick", "test-model")

    async def cancel_run() -> None:
        task = asyncio.create_task(
            run_benchmark(orchestrator, (scenario,), config, _metadata(config))
        )
        await started.wait()
        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(cancel_run())


def test_model_only_runner_bypasses_system_prompt_and_grades_tool_proposal() -> None:
    @dataclass(slots=True)
    class DirectProvider(RepeatingProvider):
        tool_requests: list[ToolInferenceRequest] = field(default_factory=list)

        async def generate_with_tools(self, request: ToolInferenceRequest) -> ToolInferenceResponse:
            self.tool_requests.append(request)
            return ToolInferenceResponse(
                request.model,
                "",
                (
                    ToolCall(
                        "call-1",
                        "calculate",
                        {"operation": "multiply", "a": 37, "b": 14},
                    ),
                ),
                InferenceMetrics(prompt_eval_count=10, eval_count=4),
            )

    provider = DirectProvider()
    scenario = next(
        item for item in load_baseline_scenarios() if item.identifier == "baseline_tool_calculate"
    )
    config = BenchmarkConfig(
        "baseline",
        "test-model",
        evaluation_mode=EvaluationMode.MODEL_ONLY,
    )

    run = asyncio.run(
        run_model_only_benchmark(
            provider,
            create_builtin_registry(),
            (scenario,),
            config,
            _metadata(config),
        )
    )

    assert run.results[0].status is BenchmarkStatus.PASS
    assert [message.role.value for message in provider.tool_requests[0].messages] == ["user"]
    assert run.results[0].performance.inference_metrics[0].prompt_eval_count == 10


def test_harness_runs_the_same_versioned_baseline_scenario() -> None:
    @dataclass(slots=True)
    class ExactProvider(RepeatingProvider):
        async def generate(self, request: InferenceRequest) -> InferenceResponse:
            self.requests.append(request)
            return InferenceResponse(request.model, "azul")

    scenario = next(
        item
        for item in load_baseline_scenarios()
        if item.identifier == "baseline_instruction_exact"
    )
    provider = ExactProvider()
    config = BenchmarkConfig("baseline", "test-model")

    run = asyncio.run(
        run_benchmark(
            CoreOrchestrator(provider),
            (scenario,),
            config,
            _metadata(config),
        )
    )

    assert run.results[0].status is BenchmarkStatus.PASS
    assert provider.requests[0].messages[0].role.value == "system"


def test_simulated_model_only_and_harness_comparison_uses_the_same_case() -> None:
    scenario = BenchmarkScenario(
        "paired_comparison_case",
        BenchmarkCategory.PERFORMANCE,
        "Paired deterministic completion",
        ("Responda em uma frase: explique uma variável.",),
        EffortLevel.INSTANT,
        EvaluationStrategy.COMPLETION,
    )
    model_only_config = BenchmarkConfig(
        "performance",
        "test-model",
        evaluation_mode=EvaluationMode.MODEL_ONLY,
    )
    harness_config = BenchmarkConfig("performance", "test-model")

    model_only = asyncio.run(
        run_model_only_benchmark(
            RepeatingProvider(),
            create_builtin_registry(),
            (scenario,),
            model_only_config,
            _metadata(model_only_config),
        )
    )
    harness = asyncio.run(
        run_benchmark(
            CoreOrchestrator(RepeatingProvider()),
            (scenario,),
            harness_config,
            _metadata(harness_config),
        )
    )

    assert model_only.results[0].scenario_id == harness.results[0].scenario_id
    assert model_only.results[0].status is harness.results[0].status is BenchmarkStatus.PASS
    assert model_only.config.evaluation_mode is EvaluationMode.MODEL_ONLY
    assert harness.config.evaluation_mode is EvaluationMode.KOSMOS_HARNESS


def test_simulated_effort_probes_run_the_same_prompt_at_all_supported_levels() -> None:
    efforts = (
        EffortLevel.INSTANT,
        EffortLevel.LOW,
        EffortLevel.MEDIUM,
        EffortLevel.HIGH,
    )
    probes = select_suite("performance", efforts=efforts)
    probes = tuple(item for item in probes if item.identifier.startswith("effort_probe_"))
    config = BenchmarkConfig("performance", "test-model", repetitions=1, warmup_runs=0)
    run = asyncio.run(
        run_benchmark(
            CoreOrchestrator(RepeatingProvider()),
            probes,
            config,
            _metadata(config),
        )
    )

    assert len(probes) == len(efforts)
    assert len({scenario.messages for scenario in probes}) == 1
    assert all(result.status is BenchmarkStatus.PASS for result in run.results)
    assert {result.orchestration_metrics.effort for result in run.results} == set(efforts)


def test_reports_export_json_and_markdown_without_overwrite(tmp_path) -> None:
    provider = RepeatingProvider()
    orchestrator = CoreOrchestrator(provider)
    scenario = BenchmarkScenario(
        "report_case",
        BenchmarkCategory.PERFORMANCE,
        "Report case",
        ("Prompt",),
        EffortLevel.LOW,
        EvaluationStrategy.COMPLETION,
    )
    config = BenchmarkConfig("performance", "test-model")
    run = asyncio.run(run_benchmark(orchestrator, (scenario,), config, _metadata(config)))

    json_path, markdown_path = export_reports(run, tmp_path / "benchmark-results" / "run")
    document = json.loads(json_path.read_text(encoding="utf-8"))

    assert document["schema_version"] == 2
    assert document["execution"] == "SIMULATED"
    assert document["config"]["evaluation_mode"] == "kosmos_harness"
    assert document["metadata"]["execution_mode"] == "SIMULATED"
    assert document["metadata"]["environment"] == {}
    assert document["metadata"]["resource_metrics"] == {}
    assert document["validation"] == "pending_maintainer_review"
    assert document["summary"]["deterministic_success_rate"] == 1.0
    assert document["summary"]["latency_seconds"]["p50"] >= 0
    assert document["summary"]["throughput_tokens_per_second"] == 10.0
    assert document["summary"]["policy_violations"] is None
    assert "policy_violations" in document["summary"]["unavailable_metrics"]
    assert document["results"][0]["orchestration_metrics"]["inference_metric_indices"] == [1]
    assert "PENDING MAINTAINER REVIEW" in markdown_path.read_text(encoding="utf-8")
    terminal = render_terminal(run)
    assert "Execution: SIMULATED" in terminal
    assert "Generation speed: 10.00 tokens/s" in terminal
    with pytest.raises(FileExistsError):
        export_reports(run, tmp_path / "benchmark-results" / "run")


def test_exported_execution_trace_excludes_prompt_and_response_content(tmp_path) -> None:
    provider = RepeatingProvider()
    scenario = BenchmarkScenario(
        "trace_privacy_case",
        BenchmarkCategory.STABILITY,
        "Synthetic privacy marker",
        ("PRIVATE-SYNTHETIC-PROMPT-739",),
        EffortLevel.LOW,
        EvaluationStrategy.COMPLETION,
    )
    config = BenchmarkConfig("quick", "test-model")
    run = asyncio.run(
        run_benchmark(CoreOrchestrator(provider), (scenario,), config, _metadata(config))
    )
    json_path, _ = export_reports(run, tmp_path / "trace-privacy")
    document = json.loads(json_path.read_text(encoding="utf-8"))
    trace = document["results"][0]["orchestration_metrics"]["trace"]

    assert "PRIVATE-SYNTHETIC-PROMPT-739" not in json.dumps(trace)
    assert "Completed" not in json.dumps(trace)


def test_explicit_json_export_preserves_synthetic_tool_audit_evidence(tmp_path) -> None:
    config = BenchmarkConfig("quick", "test-model")
    call = ToolCall(
        "call-1",
        "calculate",
        {"operation": "multiply", "a": 125, "b": 32},
    )
    tool_result = ToolResult(
        "call-1",
        "calculate",
        ToolResultStatus.SUCCESS,
        {"result": 4_000},
    )
    result = ScenarioResult(
        "multiplication",
        BenchmarkCategory.TOOL_CALLING,
        1,
        False,
        BenchmarkStatus.PASS,
        "O resultado é 4.000.",
        "all checks passed",
        tool_results=(tool_result,),
        tool_calls=(call,),
    )
    run = BenchmarkRun(config, _metadata(config), (result,))

    json_path, markdown_path = export_reports(run, tmp_path / "benchmark-results" / "audit")
    document = json.loads(json_path.read_text(encoding="utf-8"))
    exported = document["results"][0]

    assert exported["response"] == "O resultado é 4.000."
    assert exported["tool_calls"][0]["arguments"] == {
        "operation": "multiply",
        "a": 125,
        "b": 32,
    }
    assert exported["tool_results"][0]["data"] == {"result": 4_000}
    assert "O resultado é 4.000." not in markdown_path.read_text(encoding="utf-8")
