"""Simulated evaluations for the Stage 02B.4 reliability overlay."""

import asyncio

from tests.unit.core.orchestration.test_engine import ScriptedProvider

from kosmos.benchmarking.baseline import BASELINE_DATASET_VERSION, load_baseline_scenarios
from kosmos.benchmarking.tool_reliability_evaluation import (
    BASELINE_TOOL_RELIABILITY_EXPECTATIONS,
    TOOL_RELIABILITY_EVALUATION_VERSION,
    ToolReliabilityStatus,
    evaluate_tool_reliability,
)
from kosmos.core.orchestration import CoreOrchestrator
from kosmos.intelligence.models import InferenceResponse
from kosmos.intelligence.tools import (
    ToolAuthorization,
    ToolCall,
    ToolInferenceResponse,
    create_builtin_registry,
)


def test_overlay_preserves_baseline_and_passes_no_tool_evidence() -> None:
    scenarios = {scenario.identifier: scenario for scenario in load_baseline_scenarios()}
    provider = ScriptedProvider(
        tool_responses=[ToolInferenceResponse("model", "Preciso de outro valor.", ())]
    )
    orchestrator = CoreOrchestrator(provider, tool_registry=create_builtin_registry())
    session = orchestrator.create_session()
    result = asyncio.run(
        orchestrator.generate(
            session.session_id,
            "Some 10 para mim.",
            model="model",
            authorization=ToolAuthorization(("calculate",)),
            selected_tools=("calculate",),
        )
    )

    evaluation = evaluate_tool_reliability(scenarios["baseline_ambiguous_arithmetic"], result)

    assert BASELINE_DATASET_VERSION == "1.1.0"
    assert TOOL_RELIABILITY_EVALUATION_VERSION == "1.0.0"
    assert set(BASELINE_TOOL_RELIABILITY_EXPECTATIONS).issubset(scenarios)
    assert evaluation.status is ToolReliabilityStatus.PASS


def test_overlay_detects_wrong_tool_arguments() -> None:
    scenarios = {scenario.identifier: scenario for scenario in load_baseline_scenarios()}
    wrong = ToolCall("call_1", "calculate", {"operation": "add", "a": 37, "b": 14})
    provider = ScriptedProvider(
        tool_responses=[
            ToolInferenceResponse("model", "", (wrong,)),
            ToolInferenceResponse("model", "resultado", ()),
        ]
    )
    orchestrator = CoreOrchestrator(provider, tool_registry=create_builtin_registry())
    session = orchestrator.create_session()
    result = asyncio.run(
        orchestrator.generate(
            session.session_id,
            "Quanto é 37 multiplicado por 14?",
            model="model",
            authorization=ToolAuthorization(("calculate", "count_items")),
            selected_tools=("calculate", "count_items"),
        )
    )

    evaluation = evaluate_tool_reliability(scenarios["baseline_tool_calculate"], result)

    assert evaluation.status is ToolReliabilityStatus.FAIL
    assert "arguments matched: False" in evaluation.checks


def test_overlay_requires_real_failure_result_for_failure_claims() -> None:
    scenarios = {scenario.identifier: scenario for scenario in load_baseline_scenarios()}
    provider = ScriptedProvider(text_responses=[InferenceResponse("model", "Divisão impossível.")])
    orchestrator = CoreOrchestrator(provider, tool_registry=create_builtin_registry())
    session = orchestrator.create_session()
    result = asyncio.run(
        orchestrator.generate(
            session.session_id,
            "Divida 100 por zero.",
            model="model",
        )
    )

    evaluation = evaluate_tool_reliability(scenarios["baseline_failure_division_zero"], result)

    assert evaluation.status is ToolReliabilityStatus.FAIL
    assert "expected failure recorded: False" in evaluation.checks
