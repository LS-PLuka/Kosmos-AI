"""Voice scenario selection, runner, and privacy-safe report tests."""

import json
from datetime import UTC, datetime

import pytest

from kosmos.benchmarking.models import BenchmarkStatus
from kosmos.benchmarking.voice.models import (
    VoiceBenchmarkConfig,
    VoiceBenchmarkMetadata,
    VoiceExecutionMode,
    VoiceSuite,
)
from kosmos.benchmarking.voice.reporting import export_voice_reports
from kosmos.benchmarking.voice.runner import run_voice_benchmark
from kosmos.benchmarking.voice.scenarios import (
    VOICE_SCENARIO_VERSION,
    list_voice_scenarios,
    select_voice_scenarios,
)


def _metadata() -> VoiceBenchmarkMetadata:
    return VoiceBenchmarkMetadata(
        "0.1.0",
        "3.12",
        "TestOS",
        datetime(2026, 1, 1, tzinfo=UTC),
        VOICE_SCENARIO_VERSION,
    )


def test_catalog_identifiers_are_unique_and_all_suites_select_scenarios() -> None:
    catalog = list_voice_scenarios()

    assert len(catalog) == len({scenario.identifier for scenario in catalog})
    assert all(select_voice_scenarios(suite) for suite in VoiceSuite)


def test_selection_rejects_scenario_outside_selected_suite() -> None:
    with pytest.raises(ValueError, match="not in suite"):
        select_voice_scenarios(VoiceSuite.QUICK, ("offline_operation",))


def test_simulated_run_separates_warmups_and_manual_or_unsupported_evidence() -> None:
    scenarios = select_voice_scenarios(VoiceSuite.QUICK)
    config = VoiceBenchmarkConfig(
        VoiceSuite.QUICK,
        VoiceExecutionMode.SIMULATED,
        repetitions=2,
        warmup_runs=1,
    )

    run = run_voice_benchmark(scenarios, config, _metadata())

    assert len(run.results) == len(scenarios) * 3
    assert all(result.status is BenchmarkStatus.SKIPPED for result in run.results if result.warmup)
    assert all("microphone" not in result.metrics for result in run.results)


def test_live_interaction_requires_explicit_hardware_authorization() -> None:
    with pytest.raises(ValueError, match="hardware authorization"):
        VoiceBenchmarkConfig(VoiceSuite.REALTIME, VoiceExecutionMode.LIVE_INTERACTION)


def test_reports_refuse_overwrite_and_exclude_audio_and_transcripts(tmp_path) -> None:
    config = VoiceBenchmarkConfig(VoiceSuite.QUICK, VoiceExecutionMode.SIMULATED)
    run = run_voice_benchmark(select_voice_scenarios(VoiceSuite.QUICK), config, _metadata())

    json_path, markdown_path = export_voice_reports(run, tmp_path / "voice-results" / "quick")
    document = json.loads(json_path.read_text(encoding="utf-8"))

    assert document["execution_mode"] == "SIMULATED"
    assert document["physical_validation"] == "not_established"
    assert "transcript" not in json_path.read_text(encoding="utf-8").casefold()
    assert "raw_pcm" not in json_path.read_text(encoding="utf-8").casefold()
    assert "physical validation" in markdown_path.read_text(encoding="utf-8").casefold()
    with pytest.raises(FileExistsError):
        export_voice_reports(run, tmp_path / "voice-results" / "quick")
