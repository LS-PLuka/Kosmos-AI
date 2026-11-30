"""Voice benchmark CLI safety and provenance tests."""

import pytest

import kosmos.benchmarking.voice.main as voice_main


def test_help_and_listing_are_side_effect_free(capsys) -> None:
    assert voice_main.main(["--list-scenarios"]) == voice_main.EXIT_OK
    output = capsys.readouterr().out

    assert "audio_pcm_integrity" in output
    assert "offline_operation" in output


def test_execution_requires_explicit_mode() -> None:
    with pytest.raises(SystemExit) as error:
        voice_main.main(["--suite", "quick"])

    assert error.value.code == voice_main.EXIT_USAGE


def test_live_interaction_requires_hardware_authorization() -> None:
    with pytest.raises(SystemExit) as error:
        voice_main.main(["--live-interaction", "--suite", "realtime"])

    assert error.value.code == voice_main.EXIT_USAGE


def test_simulated_quick_run_reports_provenance(capsys) -> None:
    assert voice_main.main(["--simulated", "--suite", "quick"]) == voice_main.EXIT_OK
    output = capsys.readouterr().out

    assert "Execution: SIMULATED" in output
    assert "Physical validation: NOT ESTABLISHED" in output
