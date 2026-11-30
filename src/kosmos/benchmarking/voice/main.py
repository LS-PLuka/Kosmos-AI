"""Side-effect-free command line entry point for Stage 02.8 voice benchmarks."""

import argparse
import platform
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from kosmos.benchmarking.voice.models import (
    VoiceBenchmarkConfig,
    VoiceBenchmarkMetadata,
    VoiceExecutionMode,
    VoiceSuite,
)
from kosmos.benchmarking.voice.reporting import export_voice_reports, render_voice_terminal
from kosmos.benchmarking.voice.runner import run_voice_benchmark
from kosmos.benchmarking.voice.scenarios import (
    VOICE_SCENARIO_VERSION,
    list_voice_scenarios,
    select_voice_scenarios,
)

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kosmos-voice-benchmark",
        description="Run bounded voice validation with explicit evidence provenance.",
    )
    parser.add_argument("--list-scenarios", action="store_true")
    parser.add_argument(
        "--suite", choices=tuple(item.value for item in VoiceSuite), default="quick"
    )
    parser.add_argument("--scenario", action="append", default=[], metavar="ID")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--simulated", action="store_const", const=VoiceExecutionMode.SIMULATED, dest="mode"
    )
    modes.add_argument(
        "--live-component",
        action="store_const",
        const=VoiceExecutionMode.LIVE_COMPONENT,
        dest="mode",
    )
    modes.add_argument(
        "--live-interaction",
        action="store_const",
        const=VoiceExecutionMode.LIVE_INTERACTION,
        dest="mode",
    )
    modes.add_argument(
        "--manual-review",
        action="store_const",
        const=VoiceExecutionMode.MANUAL_REVIEW,
        dest="mode",
    )
    parser.add_argument("--repetitions", type=_positive_integer, default=1)
    parser.add_argument("--warm-up-runs", type=_non_negative_integer, default=0)
    parser.add_argument("--authorize-hardware", action="store_true")
    parser.add_argument("--output", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(argv)
    if arguments.list_scenarios:
        print(render_scenario_list())
        return EXIT_OK
    if arguments.mode is None:
        parser.error("execution requires an explicit mode such as --simulated")
    if arguments.mode is VoiceExecutionMode.LIVE_INTERACTION and not arguments.authorize_hardware:
        parser.error("--live-interaction requires explicit --authorize-hardware")
    try:
        suite = VoiceSuite(arguments.suite)
        config = VoiceBenchmarkConfig(
            suite,
            arguments.mode,
            tuple(arguments.scenario),
            arguments.repetitions,
            arguments.warm_up_runs,
            arguments.authorize_hardware,
        )
        scenarios = select_voice_scenarios(suite, config.scenario_ids)
        run = run_voice_benchmark(scenarios, config, _metadata())
        print(render_voice_terminal(run))
        if arguments.output is not None:
            paths = export_voice_reports(run, arguments.output)
            print(f"Reports: {paths[0]} and {paths[1]}")
    except (OSError, TypeError, ValueError) as error:
        print(f"Voice benchmark failed: {error}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_OK


def render_scenario_list() -> str:
    lines = [f"Kosmos voice scenario catalog {VOICE_SCENARIO_VERSION}", ""]
    for scenario in list_voice_scenarios():
        suites = ", ".join(suite.value for suite in scenario.suites)
        modes = ", ".join(mode.value for mode in scenario.supported_modes)
        lines.append(f"{scenario.identifier} [{suites}] [{modes}]")
        lines.append(f"  {scenario.description}")
    return "\n".join(lines)


def _metadata() -> VoiceBenchmarkMetadata:
    return VoiceBenchmarkMetadata(
        version("kosmos"),
        platform.python_version(),
        platform.platform(),
        datetime.now(UTC),
        VOICE_SCENARIO_VERSION,
    )


def _positive_integer(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be at least one")
    return parsed


def _non_negative_integer(value: str) -> int:
    parsed = int(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("value must not be negative")
    return parsed


if __name__ == "__main__":
    raise SystemExit(main())
