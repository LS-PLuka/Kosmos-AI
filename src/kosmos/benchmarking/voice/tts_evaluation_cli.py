"""Explicit CLI for the local TTS candidate and cadence matrix."""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from pathlib import Path

from kosmos.benchmarking.voice.tts_evaluation import (
    load_tts_evaluation_manifest,
    run_tts_evaluation,
    validate_tts_evaluation_artifacts,
)
from kosmos.voice.exceptions import SpeechSynthesisError

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kosmos-voice-evaluate",
        description="Validate or synthesize the fixed local Piper voice comparison matrix.",
    )
    parser.add_argument("--manifest", required=True, type=Path)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--validate-only", action="store_true")
    actions.add_argument("--authorize-synthesis", action="store_true")
    parser.add_argument("--output", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(argv)
    if arguments.authorize_synthesis and arguments.output is None:
        parser.error("--authorize-synthesis requires --output")
    if arguments.validate_only and arguments.output is not None:
        parser.error("--validate-only does not accept --output")

    try:
        manifest = load_tts_evaluation_manifest(arguments.manifest)
        if arguments.validate_only:
            validate_tts_evaluation_artifacts(manifest)
            print("TTS evaluation artifacts: VALID")
            print("Synthesis and playback: NOT STARTED")
            return EXIT_OK
        report, scorecard = asyncio.run(run_tts_evaluation(manifest, arguments.output))
    except (OSError, SpeechSynthesisError, TypeError, ValueError) as error:
        print(f"TTS evaluation failed: {error}", file=sys.stderr)
        return EXIT_ERROR

    print(f"Objective report: {report}")
    print(f"Maintainer scorecard: {scorecard}")
    print("Playback and subjective approval: NOT PERFORMED")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
