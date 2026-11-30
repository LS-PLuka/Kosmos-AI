"""Explicit diagnostics for the bounded Stage 02.6 voice pipeline."""

import argparse
import asyncio
import sys
from collections.abc import Callable, Sequence

from kosmos.core.config import DEFAULT_OLLAMA_MODEL, load_settings
from kosmos.core.orchestration import CoreOrchestrator, EffortLevel
from kosmos.intelligence.providers.ollama import OllamaProvider
from kosmos.voice.audio import AudioFormat
from kosmos.voice.audio.adapters.sounddevice import (
    SoundDeviceCapture,
    SoundDeviceDiscovery,
    SoundDevicePlayback,
)
from kosmos.voice.config import load_voice_settings
from kosmos.voice.exceptions import VoiceError
from kosmos.voice.orchestration import VoiceInteractionRequest, VoiceOrchestrator
from kosmos.voice.stt.adapters.faster_whisper import (
    FasterWhisperRecognizer,
    load_faster_whisper_backend,
)
from kosmos.voice.stt.config import load_stt_settings
from kosmos.voice.tts.adapters.piper import PiperExternalProcessSynthesizer
from kosmos.voice.tts.config import load_tts_settings
from kosmos.voice.tts.models import SpeechSynthesisSettings
from kosmos.voice.vad.adapters.silero import SileroVoiceActivityDetector, load_silero_backend
from kosmos.voice.vad.config import load_vad_settings
from kosmos.voice.vad.segmentation import DeterministicSpeechSegmenter

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_INTERRUPTED = 130


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kosmos-voice",
        description="Inspect or explicitly run one bounded local voice interaction.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="inspect configuration without opening audio devices")
    interact = subparsers.add_parser("interact", help="run explicitly activated interactions")
    interact.add_argument("--duration", type=float, default=5.0)
    interact.add_argument("--count", type=int, default=1)
    interact.add_argument("--model")
    interact.add_argument("--effort", choices=[level.value for level in EffortLevel], default="low")
    interact.add_argument("--no-playback", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        return asyncio.run(run_command(arguments))
    except KeyboardInterrupt:
        print("Voice interaction interrupted; cleanup was requested.", file=sys.stderr)
        return EXIT_INTERRUPTED
    except (VoiceError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_ERROR


async def run_command(arguments: argparse.Namespace) -> int:
    voice = load_voice_settings()
    vad = load_vad_settings()
    stt = load_stt_settings()
    tts = load_tts_settings()
    core = load_settings()

    if arguments.command == "status":
        readiness = (
            _readiness("Audio backend", lambda: SoundDeviceDiscovery().list_devices()),
            _readiness("VAD model/runtime", lambda: (vad.validate_model(), load_silero_backend())),
            _readiness(
                "STT model/runtime", lambda: (stt.validate_model(), load_faster_whisper_backend())
            ),
            _readiness(
                "TTS executable/model",
                lambda: _require(PiperExternalProcessSynthesizer(tts).is_available()),
            ),
        )
        _render_status(voice.enabled, vad.enabled, stt.enabled, tts.enabled, tts.volume, readiness)
        return EXIT_OK
    if arguments.count < 1 or arguments.count > 100:
        raise ValueError("Interaction count must be from 1 to 100")
    if not 0 < arguments.duration <= voice.capture_duration_limit_seconds:
        raise ValueError("Capture duration is outside the configured bounded limit")

    model = arguments.model or core.ollama_model or DEFAULT_OLLAMA_MODEL
    provider = OllamaProvider(core)
    capture = SoundDeviceCapture(
        voice_enabled=voice.enabled,
        duration_limit_seconds=voice.capture_duration_limit_seconds,
    )
    playback = SoundDevicePlayback()
    detector = SileroVoiceActivityDetector(vad)
    recognizer = FasterWhisperRecognizer(stt)
    synthesizer = PiperExternalProcessSynthesizer(tts)
    orchestrator = CoreOrchestrator(provider)
    session = orchestrator.create_session()
    pipeline = VoiceOrchestrator(
        capture=capture,
        detector=detector,
        segmenter=DeterministicSpeechSegmenter(vad),
        recognizer=recognizer,
        core=orchestrator,
        synthesizer=synthesizer,
        playback=playback,
        input_format=AudioFormat(voice.input_sample_rate, voice.input_channels),
        input_device=voice.input_device,
        output_device=voice.output_device,
        block_size=voice.block_size,
        voice_identifier=tts.voice_identifier,
        synthesis_settings=SpeechSynthesisSettings(tts.length_scale, tts.synthesis_volume),
        speech_output_gain=tts.volume,
        stereo_output=tts.output_channels == 2,
        state_observer=lambda state: print(f"State: {state.value}"),
    )

    try:
        async with provider:
            for index in range(arguments.count):
                print(f"Interaction {index + 1}/{arguments.count}: explicit capture starting.")
                result = await pipeline.interact(
                    VoiceInteractionRequest(
                        session.session_id,
                        model,
                        arguments.duration,
                        effort=EffortLevel(arguments.effort),
                        play_audio=not arguments.no_playback,
                    )
                )
                _render_result(result)
                if result.status.value != "completed":
                    return EXIT_ERROR
    finally:
        orchestrator.delete_session(session.session_id)
        await synthesizer.close()
        await recognizer.close()
        detector.close()
        playback.close()
        capture.close()

    return EXIT_OK


def _render_status(
    capture_enabled: bool,
    vad_enabled: bool,
    stt_enabled: bool,
    tts_enabled: bool,
    output_gain: float,
    readiness: tuple[str, ...],
) -> None:
    print("Voice orchestration status (configuration only; no device was opened)")
    print(f"  Capture enabled: {capture_enabled}")
    print(f"  VAD enabled: {vad_enabled}")
    print(f"  STT enabled: {stt_enabled}")
    print(f"  TTS enabled: {tts_enabled}")
    print(f"  Speech output gain: {output_gain:g}")
    for item in readiness:
        print(f"  {item}")
    print("  Manual activation: available when required components are configured")
    print("  Kosmos wake-word classifier: unavailable until a trained model is supplied")


def _readiness(label: str, check: Callable[[], object]) -> str:
    try:
        check()
    except (VoiceError, ImportError, OSError, ValueError):
        return f"{label}: unavailable or incomplete"
    return f"{label}: available"


def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("required component is unavailable")


def _render_result(result: object) -> None:
    print(f"Status: {result.status.value}")
    if result.transcript:
        print(f"Transcript: {result.transcript}")
    if result.response:
        print(f"Kosmos: {result.response}")
    if result.failure:
        print(f"Failure: {result.failure}")
    print(f"Total duration: {result.metrics.total_seconds:.3f} seconds")


if __name__ == "__main__":
    raise SystemExit(main())
