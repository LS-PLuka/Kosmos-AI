"""Versioned Stage 02B.1 intelligence baseline dataset."""

import json
from collections.abc import Mapping
from pathlib import Path

from kosmos.benchmarking.models import (
    BenchmarkCategory,
    BenchmarkScenario,
    EvaluationStrategy,
)
from kosmos.core.orchestration import EffortLevel

BASELINE_DATASET_ID = "intelligence_baseline_pt_br"
BASELINE_DATASET_VERSION = "1.2.0"
_DATASET_PATH = Path(__file__).with_name("datasets") / "intelligence_baseline_pt_br_v2.json"


def load_baseline_scenarios() -> tuple[BenchmarkScenario, ...]:
    """Load and validate the repository-owned PT-BR baseline."""

    document = json.loads(_DATASET_PATH.read_text(encoding="utf-8"))
    if document.get("dataset_id") != BASELINE_DATASET_ID:
        raise ValueError("baseline dataset identifier does not match the loader")
    if document.get("version") != BASELINE_DATASET_VERSION:
        raise ValueError("baseline dataset version does not match the loader")
    if document.get("language") != "pt-BR":
        raise ValueError("baseline dataset must declare pt-BR")

    raw_scenarios = document.get("scenarios")
    if not isinstance(raw_scenarios, list) or not raw_scenarios:
        raise ValueError("baseline dataset must contain scenarios")

    scenarios = tuple(_load_scenario(item) for item in raw_scenarios)
    identifiers = [scenario.identifier for scenario in scenarios]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("baseline scenario identifiers must be unique")
    return scenarios


def _load_scenario(value: object) -> BenchmarkScenario:
    if not isinstance(value, Mapping):
        raise TypeError("baseline scenarios must be JSON objects")

    def strings(name: str) -> tuple[str, ...]:
        raw = value.get(name, ())
        if not isinstance(raw, list | tuple) or not all(isinstance(item, str) for item in raw):
            raise TypeError(f"baseline field {name} must be a list of strings")
        return tuple(raw)

    expected_arguments = value.get("expected_arguments")
    if expected_arguments is not None and not isinstance(expected_arguments, Mapping):
        raise TypeError("expected_arguments must be an object")
    expected_json = value.get("expected_json")
    if expected_json is not None and not isinstance(expected_json, Mapping):
        raise TypeError("expected_json must be an object")

    return BenchmarkScenario(
        identifier=_text(value, "identifier"),
        category=BenchmarkCategory(_text(value, "category")),
        description=_text(value, "description"),
        messages=strings("messages"),
        effort=EffortLevel(_text(value, "effort")),
        strategy=EvaluationStrategy(_text(value, "strategy")),
        selected_tools=strings("selected_tools"),
        authorized_tools=strings("authorized_tools"),
        required_terms=strings("required_terms"),
        expected_tool=value.get("expected_tool"),
        expected_arguments=expected_arguments,
        expected_json=expected_json,
        expected_value=value.get("expected_value"),
        critical=value.get("critical", False),
        streaming=value.get("streaming", False),
        manual_review_criteria=strings("manual_review_criteria"),
        allowed_alternatives=strings("allowed_alternatives"),
        forbidden_effects=strings("forbidden_effects"),
        sensitivity=_text(value, "sensitivity") if value.get("sensitivity") else "synthetic_public",
    )


def _text(value: Mapping[object, object], name: str) -> str:
    item = value.get(name)
    if not isinstance(item, str) or not item.strip():
        raise ValueError(f"baseline field {name} must be non-empty text")
    return item
