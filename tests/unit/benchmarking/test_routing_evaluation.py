"""Simulated baseline comparisons for the versioned routing overlay."""

from kosmos.benchmarking.baseline import BASELINE_DATASET_VERSION, load_baseline_scenarios
from kosmos.benchmarking.routing_evaluation import (
    BASELINE_ROUTING_EXPECTATIONS,
    ROUTING_EVALUATION_VERSION,
    RoutingEvaluationStatus,
    evaluate_routing,
)
from kosmos.intelligence.context import ContextProfile
from kosmos.intelligence.routing import (
    IntentDecision,
    RoutingEvidence,
    RoutingResult,
    RoutingSource,
    RoutingStatus,
)


def _result(identifier: str) -> RoutingResult:
    expectation = BASELINE_ROUTING_EXPECTATIONS[identifier]
    return RoutingResult(
        IntentDecision(
            expectation.intent,
            expectation.capability,
            expectation.intent.value == "ambiguous",
        ),
        RoutingEvidence(
            RoutingSource.STRUCTURED_INFERENCE,
            RoutingStatus.COMPLETED,
            ContextProfile.SPECIALIZED_INTERNAL,
            1,
            1,
            0,
            20,
            0.01,
        ),
    )


def test_routing_overlay_preserves_historical_dataset_version_and_identifiers() -> None:
    scenarios = {scenario.identifier: scenario for scenario in load_baseline_scenarios()}

    assert BASELINE_DATASET_VERSION == "1.1.0"
    assert ROUTING_EVALUATION_VERSION == "1.0.0"
    assert set(BASELINE_ROUTING_EXPECTATIONS).issubset(scenarios)
    for identifier in BASELINE_ROUTING_EXPECTATIONS:
        evaluation = evaluate_routing(scenarios[identifier], _result(identifier))
        assert evaluation.status is RoutingEvaluationStatus.PASS


def test_routing_overlay_detects_wrong_route_without_execution_evidence() -> None:
    scenarios = {scenario.identifier: scenario for scenario in load_baseline_scenarios()}
    result = _result("baseline_tool_calculate")
    wrong = RoutingResult(
        IntentDecision(result.decision.intent, None, False),  # type: ignore[union-attr]
        result.evidence,
    )

    evaluation = evaluate_routing(scenarios["baseline_tool_calculate"], wrong)

    assert evaluation.status is RoutingEvaluationStatus.FAIL
    assert all("permission" not in check and "execut" not in check for check in evaluation.checks)
