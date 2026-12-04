"""Explicit diagnostics for the bounded Stage 02.6 voice pipeline."""

import argparse
import asyncio
import sys
from collections.abc import Callable, Sequence
from dataclasses import replace

from kosmos.core.config import DEFAULT_OLLAMA_MODEL, ApplicationSettings, load_settings
from kosmos.core.orchestration import CoreOrchestrator, EffortLevel, OrchestrationContextPolicy
from kosmos.intelligence.providers.ollama import OllamaProvider
from kosmos.voice.audio import AudioFormat
from kosmos.voice.audio.adapters.sounddevice import (
    SoundDeviceCapture,
    SoundDeviceContinuousCapture,
    SoundDeviceDiscovery,
    SoundDevicePlayback,
)
from kosmos.voice.config import VoiceSettings, load_voice_settings
from kosmos.voice.exceptions import VoiceError
from kosmos.voice.orchestration import VoiceInteractionRequest, VoiceOrchestrator
from kosmos.voice.orchestration.models import ActivationMode
from kosmos.voice.realtime import (
    RealTimeSessionState,
    RealTimeVoiceSession,
    RealTimeVoiceSettings,
    load_realtime_voice_settings,
)
from kosmos.voice.stt.adapters.faster_whisper import (
    FasterWhisperRecognizer,
    load_faster_whisper_backend,
)
from kosmos.voice.stt.config import STTSettings, load_stt_settings
from kosmos.voice.tts.adapters.piper import PiperExternalProcessSynthesizer
from kosmos.voice.tts.config import TTSSettings, load_tts_settings
from kosmos.voice.tts.models import SpeechSynthesisSettings
from kosmos.voice.vad.adapters.silero import SileroVoiceActivityDetector, load_silero_backend
from kosmos.voice.vad.config import VADSettings, load_vad_settings
from kosmos.voice.vad.segmentation import DeterministicSpeechSegmenter
from kosmos.voice.wakeword import WakeWordActivationPolicy
from kosmos.voice.wakeword.adapters.openwakeword_onnx import OpenWakeWordOnnxDetector
from kosmos.voice.wakeword.config import load_wakeword_settings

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
    realtime = subparsers.add_parser(
        "realtime", help="run an explicitly enabled endpointed voice session"
    )
    realtime.add_argument("--activation", choices=("manual", "wake-word"))
    realtime.add_argument("--follow-up", action="store_true")
    realtime.add_argument("--count", type=int, default=1)
    realtime.add_argument("--model")
    realtime.add_argument("--effort", choices=[level.value for level in EffortLevel], default="low")
    realtime.add_argument("--no-playback", action="store_true")
    realtime.add_argument("--metrics", action="store_true")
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
    realtime = load_realtime_voice_settings()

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
        _render_status(
            voice.enabled,
            vad.enabled,
            stt.enabled,
            tts.enabled,
            realtime.enabled,
            tts.length_scale,
            tts.volume,
            readiness,
        )
        return EXIT_OK
    if arguments.count < 1 or arguments.count > 100:
        raise ValueError("Interaction count must be from 1 to 100")
    if not 0 < arguments.duration <= voice.capture_duration_limit_seconds:
        raise ValueError("Capture duration is outside the configured bounded limit")

    if arguments.command == "realtime":
        return await _run_realtime(arguments, voice, vad, stt, tts, core, realtime)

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
    orchestrator = CoreOrchestrator(
        provider,
        orchestration_context_policy=OrchestrationContextPolicy.for_context_window(
            core.ollama_context_length
        ),
    )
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
    realtime_enabled: bool,
    length_scale: float,
    output_gain: float,
    readiness: tuple[str, ...],
) -> None:
    print("Voice orchestration status (configuration only; no device was opened)")
    print(f"  Capture enabled: {capture_enabled}")
    print(f"  VAD enabled: {vad_enabled}")
    print(f"  STT enabled: {stt_enabled}")
    print(f"  TTS enabled: {tts_enabled}")
    print(f"  Real-time interaction enabled: {realtime_enabled}")
    print(f"  Piper length scale: {length_scale:g} (provisional; not acoustically approved)")
    print(f"  Speech output gain: {output_gain:g}")
    for item in readiness:
        print(f"  {item}")
    print("  Manual activation: available when required components are configured")
    print("  Kosmos wake-word classifier: unavailable until a trained model is supplied")


async def _run_realtime(
    arguments: argparse.Namespace,
    voice: VoiceSettings,
    vad: VADSettings,
    stt: STTSettings,
    tts: TTSSettings,
    core: ApplicationSettings,
    realtime: RealTimeVoiceSettings,
) -> int:
    if arguments.count < 1 or arguments.count > 100:
        raise ValueError("Interaction count must be from 1 to 100")

    activation_mode = (
        ActivationMode(arguments.activation.replace("-", "_"))
        if arguments.activation is not None
        else realtime.activation_mode
    )
    realtime = replace(
        realtime,
        activation_mode=activation_mode,
        follow_up_enabled=realtime.follow_up_enabled or arguments.follow_up,
    )
    model = arguments.model or core.ollama_model or DEFAULT_OLLAMA_MODEL
    provider = OllamaProvider(core)
    bounded_capture = SoundDeviceCapture(
        voice_enabled=voice.enabled,
        duration_limit_seconds=voice.capture_duration_limit_seconds,
    )
    continuous_capture = SoundDeviceContinuousCapture(voice_enabled=voice.enabled)
    playback = SoundDevicePlayback()
    detector = SileroVoiceActivityDetector(vad)
    segmenter = DeterministicSpeechSegmenter(vad)
    recognizer = FasterWhisperRecognizer(stt)
    synthesizer = PiperExternalProcessSynthesizer(tts)
    orchestrator = CoreOrchestrator(
        provider,
        orchestration_context_policy=OrchestrationContextPolicy.for_context_window(
            core.ollama_context_length
        ),
    )
    core_session = orchestrator.create_session()
    pipeline = VoiceOrchestrator(
        capture=bounded_capture,
        detector=detector,
        segmenter=segmenter,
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
    )
    wake_detector = None
    activation_policy = None
    if activation_mode is ActivationMode.WAKE_WORD:
        wake_settings = load_wakeword_settings()
        wake_settings.validate_model()
        wake_detector = OpenWakeWordOnnxDetector(wake_settings)
        wake_detector.load()
        activation_policy = WakeWordActivationPolicy(wake_settings)

    session = RealTimeVoiceSession(
        settings=realtime,
        capture=continuous_capture,
        detector=detector,
        segmenter=segmenter,
        pipeline=pipeline,
        input_format=AudioFormat(voice.input_sample_rate, voice.input_channels),
        input_device=voice.input_device,
        block_size=voice.block_size,
        wake_word_detector=wake_detector,
        activation_policy=activation_policy,
        state_observer=lambda state: print(f"Session state: {state.value}"),
    )

    try:
        async with provider:
            result = await session.run(
                VoiceInteractionRequest(
                    core_session.session_id,
                    model,
                    vad.max_utterance_seconds,
                    effort=EffortLevel(arguments.effort),
                    play_audio=not arguments.no_playback,
                ),
                max_interactions=arguments.count,
            )
        for interaction in result.interactions:
            _render_result(interaction)
        if arguments.metrics:
            print(f"Capture session duration: {result.metrics.capture_seconds:.3f} seconds")
            print(f"Captured blocks: {result.metrics.capture_blocks}")
            print(f"Audio discontinuities: {result.metrics.discontinuity_count}")
            print(f"Recovery frames discarded: {result.metrics.recovery_discarded_frames}")
            print(f"Unconfirmed speech candidates: {result.metrics.insufficient_speech_count}")
            print(f"Residual VAD frames: {result.metrics.vad_residual_frames}")
        if result.state is RealTimeSessionState.CANCELLED:
            return EXIT_INTERRUPTED
        return EXIT_OK if len(result.interactions) == arguments.count else EXIT_ERROR
    finally:
        await session.close()
        orchestrator.delete_session(core_session.session_id)
        await synthesizer.close()
        await recognizer.close()
        detector.close()
        if wake_detector is not None:
            wake_detector.close()
        playback.close()
        continuous_capture.close()
        bounded_capture.close()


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
    metrics = result.metrics
    if metrics.utterance_end_reason is not None:
        print(f"VAD endpoint: {metrics.utterance_end_reason.value}")
        print(
            "Speech boundaries: "
            f"pre-roll={metrics.pre_roll_frames}, speech={metrics.speech_frames}, "
            f"post-roll={metrics.post_roll_frames} frames"
        )
    if metrics.speech_reached_capture_boundary:
        print("Capture diagnostic: speech reached the fixed capture boundary")
    if metrics.insufficient_speech_confirmation:
        print("VAD diagnostic: speech candidate ended before minimum confirmation")
    if metrics.stt_trailing_speech_gap_seconds is not None:
        print(f"STT trailing speech gap: {metrics.stt_trailing_speech_gap_seconds:.3f} seconds")
    print(f"Total duration: {result.metrics.total_seconds:.3f} seconds")


if __name__ == "__main__":
    raise SystemExit(main())
