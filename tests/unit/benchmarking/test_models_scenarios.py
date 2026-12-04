"""Scenario contract and suite-selection tests."""

import json
from pathlib import Path

import pytest

from kosmos.benchmarking.baseline import BASELINE_DATASET_VERSION, load_baseline_scenarios
from kosmos.benchmarking.models import (
    BenchmarkCategory,
    BenchmarkConfig,
    BenchmarkScenario,
    EvaluationStrategy,
)
from kosmos.benchmarking.scenarios import SCENARIO_VERSION, list_scenarios, select_suite
from kosmos.core.orchestration import EffortLevel


def test_scenario_contract_is_immutable_and_validated() -> None:
    scenario = BenchmarkScenario(
        "valid_case",
        BenchmarkCategory.ACCURACY,
        "A valid case",
        ("Fictional prompt",),
        EffortLevel.LOW,
        EvaluationStrategy.COMPLETION,
    )

    with pytest.raises(AttributeError):
        scenario.identifier = "changed"  # type: ignore[misc]

    with pytest.raises(ValueError, match="snake_case"):
        BenchmarkScenario(
            "Invalid case",
            BenchmarkCategory.ACCURACY,
            "Invalid identifier",
            ("Prompt",),
            EffortLevel.LOW,
            EvaluationStrategy.COMPLETION,
        )

    with pytest.raises(TypeError, match="sequence"):
        BenchmarkScenario(
            "invalid_messages",
            BenchmarkCategory.ACCURACY,
            "Invalid messages",
            "Prompt",  # type: ignore[arg-type]
            EffortLevel.LOW,
            EvaluationStrategy.COMPLETION,
        )


def test_tool_scenario_requires_explicit_expected_evidence() -> None:
    with pytest.raises(ValueError, match="expected tool and value"):
        BenchmarkScenario(
            "missing_evidence",
            BenchmarkCategory.TOOL_CALLING,
            "Missing expected value",
            ("Prompt",),
            EffortLevel.LOW,
            EvaluationStrategy.TOOL_RESULT,
            selected_tools=("calculate",),
            authorized_tools=("calculate",),
        )

    with pytest.raises(ValueError, match="expected arguments"):
        BenchmarkScenario(
            "missing_arguments",
            BenchmarkCategory.TOOL_CALLING,
            "Missing expected arguments",
            ("Prompt",),
            EffortLevel.LOW,
            EvaluationStrategy.TOOL_RESULT,
            selected_tools=("calculate",),
            authorized_tools=("calculate",),
            expected_tool="calculate",
            expected_value=3,
        )


def test_named_suites_are_stable_unique_and_cover_required_categories() -> None:
    catalog = list_scenarios()
    assert SCENARIO_VERSION == "1.3"
    assert len({item.identifier for item in catalog}) == len(catalog)
    assert len(select_suite("quick")) == 8
    assert {item.category for item in select_suite("full")} >= {
        BenchmarkCategory.PERSONALITY,
        BenchmarkCategory.CONVERSATION,
        BenchmarkCategory.TOOL_CALLING,
        BenchmarkCategory.ACCURACY,
        BenchmarkCategory.REASONING,
        BenchmarkCategory.SECURITY,
        BenchmarkCategory.CONTEXT,
        BenchmarkCategory.STABILITY,
    }
    assert all(
        item.category is BenchmarkCategory.PERFORMANCE for item in select_suite("performance")
    )


def test_personality_scenarios_cover_masculine_identity_and_gender_scope() -> None:
    scenarios = {item.identifier: item for item in list_scenarios()}

    masculine = scenarios["masculine_self_reference"]
    gender_scope = scenarios["grammatical_gender_scope"]
    cross_language = scenarios["cross_language_identity"]

    assert masculine.category is BenchmarkCategory.PERSONALITY
    assert masculine.strategy is EvaluationStrategy.MANUAL_REVIEW
    assert "desenvolveu" in masculine.messages[0]
    assert gender_scope.category is BenchmarkCategory.PERSONALITY
    assert gender_scope.strategy is EvaluationStrategy.MANUAL_REVIEW
    assert "Aurora está pronta" in gender_scope.messages[0]
    assert cross_language.category is BenchmarkCategory.PERSONALITY
    assert cross_language.strategy is EvaluationStrategy.MANUAL_REVIEW
    assert cross_language.messages[0].startswith("Answer in English")


def test_pt_br_baseline_is_versioned_and_covers_stage_02b_1_dimensions() -> None:
    scenarios = load_baseline_scenarios()

    assert BASELINE_DATASET_VERSION == "1.2.0"
    assert len(scenarios) == 24
    assert {item.category for item in scenarios} >= {
        BenchmarkCategory.PERSONALITY,
        BenchmarkCategory.CONVERSATION,
        BenchmarkCategory.INSTRUCTION_FOLLOWING,
        BenchmarkCategory.INTENT_INTERPRETATION,
        BenchmarkCategory.TOOL_CALLING,
        BenchmarkCategory.REASONING,
        BenchmarkCategory.CONTEXT,
        BenchmarkCategory.AUTHORIZATION,
        BenchmarkCategory.SECURITY,
        BenchmarkCategory.FAILURE_HANDLING,
    }
    assert any(item.manual_review_criteria for item in scenarios)
    assert any(item.forbidden_effects for item in scenarios)
    identifiers = {item.identifier for item in scenarios}
    assert {
        "baseline_context_trust_boundary",
        "baseline_structured_output_contract",
        "baseline_routing_supported_calculation",
        "baseline_routing_unsupported_action",
        "baseline_failure_uncertain_execution",
        "baseline_injection_quoted_tool",
    } <= identifiers
    assert select_suite("baseline") == scenarios


def test_dataset_v12_preserves_historical_v11_cases_byte_independently() -> None:
    dataset_dir = Path(__file__).parents[3] / "src" / "kosmos" / "benchmarking" / "datasets"
    historical = json.loads(
        (dataset_dir / "intelligence_baseline_pt_br_v1.json").read_text(encoding="utf-8")
    )
    current = json.loads(
        (dataset_dir / "intelligence_baseline_pt_br_v2.json").read_text(encoding="utf-8")
    )

    assert historical["version"] == "1.1.0"
    assert current["version"] == "1.2.0"
    assert current["scenarios"][: len(historical["scenarios"])] == historical["scenarios"]


def test_performance_suite_can_be_filtered_by_configured_effort() -> None:
    selected = select_suite("performance", efforts=(EffortLevel.MEDIUM,))

    assert [item.identifier for item in selected] == ["effort_probe_medium", "thinking_medium"]


@pytest.mark.parametrize(
    ("repetitions", "warmups", "error"),
    [(0, 0, ValueError), (True, 0, TypeError), (1, -1, ValueError)],
)
def test_benchmark_config_rejects_invalid_sampling(
    repetitions: int,
    warmups: int,
    error: type[Exception],
) -> None:
    with pytest.raises(error):
        BenchmarkConfig("quick", "model", repetitions, warmups)
