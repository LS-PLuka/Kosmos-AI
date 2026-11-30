import argparse

import pytest

from kosmos.voice.orchestration_cli import build_parser, run_command


def test_parser_requires_an_explicit_command() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args([])


def test_status_does_not_start_capture_or_playback(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    arguments = argparse.Namespace(command="status")

    monkeypatch.setattr(
        "kosmos.voice.orchestration_cli._readiness",
        lambda label, _check: f"{label}: simulated",
    )

    import asyncio

    result = asyncio.run(run_command(arguments))

    assert result == 0
    output = capsys.readouterr().out
    assert "no device was opened" in output
    assert "Kosmos wake-word classifier: unavailable" in output
    assert "Speech output gain: 1" in output
    assert "Piper length scale: 1.25" in output


def test_realtime_parser_exposes_explicit_activation_and_follow_up() -> None:
    arguments = build_parser().parse_args(
        ["realtime", "--activation", "manual", "--follow-up", "--metrics"]
    )

    assert arguments.command == "realtime"
    assert arguments.activation == "manual"
    assert arguments.follow_up is True
    assert arguments.metrics is True
