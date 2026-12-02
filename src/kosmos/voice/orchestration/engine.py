"""Bounded coordination of existing voice and Core Engine contracts."""

import asyncio
import time
from collections.abc import Callable

from kosmos.core.exceptions import KosmosError
from kosmos.core.orchestration import CoreOrchestrator, OrchestrationStatus
from kosmos.voice.audio.models import AudioFormat
from kosmos.voice.audio.ports import AudioCapture, AudioPlayback
from kosmos.voice.exceptions import (
    AudioCaptureError,
    AudioConfigurationError,
    AudioPlaybackError,
    SpeechRecognitionError,
    SpeechSynthesisError,
    VoiceActivityError,
)
from kosmos.voice.orchestration.models import (
    ActivationMode,
    VoiceInteractionMetrics,
    VoiceInteractionRequest,
    VoiceInteractionResult,
    VoiceInteractionState,
    VoiceInteractionStatus,
)
from kosmos.voice.stt import (
    SpeechRecognitionRequest,
    SpeechRecognitionResult,
    SpeechRecognitionStatus,
    SpeechRecognizer,
)
from kosmos.voice.tts import (
    SpeechSynthesisRequest,
    SpeechSynthesisSettings,
    SpeechSynthesizer,
    SpeechVoice,
)
from kosmos.voice.tts.output import apply_output_gain, mono_to_stereo
from kosmos.voice.tts.text import prepare_text
from kosmos.voice.vad import (
    AudioFramer,
    SpeechEventType,
    SpeechSegmenter,
    Utterance,
    UtteranceEndReason,
    VoiceActivityDetector,
)

StateObserver = Callable[[VoiceInteractionState], None]


class VoiceInteractionBusyError(RuntimeError):
    """Raised when one orchestrator already owns an active interaction."""


class VoiceOrchestrator:
    """Own one explicit, bounded interaction while delegating component responsibilities."""

    def __init__(
        self,
        *,
        capture: AudioCapture,
        detector: VoiceActivityDetector,
        segmenter: SpeechSegmenter,
        recognizer: SpeechRecognizer,
        core: CoreOrchestrator,
        synthesizer: SpeechSynthesizer,
        playback: AudioPlayback,
        input_format: AudioFormat,
        input_device: int | None = None,
        output_device: int | None = None,
        block_size: int = 1_024,
        voice_identifier: str,
        synthesis_settings: SpeechSynthesisSettings | None = None,
        speech_output_gain: float = 1.0,
        stereo_output: bool = False,
        state_observer: StateObserver | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._capture = capture
        self._detector = detector
        self._segmenter = segmenter
        self._recognizer = recognizer
        self._core = core
        self._synthesizer = synthesizer
        self._playback = playback
        self._input_format = input_format
        self._input_device = input_device
        self._output_device = output_device
        self._block_size = block_size
        self._voice_identifier = voice_identifier
        self._synthesis_settings = synthesis_settings or SpeechSynthesisSettings()
        self._speech_output_gain = speech_output_gain
        self._stereo_output = stereo_output
        self._observer = state_observer
        self._clock = clock
        self._lock = asyncio.Lock()
        self._cancel_requested = False
        self._state = VoiceInteractionState.IDLE

        if not 0.0 <= speech_output_gain <= 1.0:
            raise AudioConfigurationError("Speech output gain must be from 0 to 1")

    @property
    def state(self) -> VoiceInteractionState:
        return self._state

    async def interact(self, request: VoiceInteractionRequest) -> VoiceInteractionResult:
        if self._lock.locked():
            raise VoiceInteractionBusyError("A voice interaction is already active")

        async with self._lock:
            self._cancel_requested = False
            return await self._run(request)

    def cancel(self) -> bool:
        if not self._lock.locked():
            return False
        self._cancel_requested = True
        if self._state is VoiceInteractionState.SPEAKING:
            self._playback.stop()
        return True

    async def _run(self, request: VoiceInteractionRequest) -> VoiceInteractionResult:
        started = self._clock()
        durations: dict[str, object] = {}
        transcript = None
        response = None
        recognition = None
        core_result = None
        synthesis = None

        try:
            if (
                request.activation_mode is ActivationMode.WAKE_WORD
                and request.wake_word_detection is None
            ):
                return self._result(
                    VoiceInteractionStatus.ACTIVATION_UNAVAILABLE,
                    started,
                    durations,
                    failure="A validated wake-word detection event is required",
                )

            if request.utterance is None:
                self._transition(VoiceInteractionState.CAPTURING)
                stage = self._clock()
                captured = await self._run_blocking(
                    self._capture.capture,
                    duration_seconds=request.capture_duration_seconds,
                    audio_format=self._input_format,
                    device=self._input_device,
                    block_size=self._block_size,
                )
                durations["capture_seconds"] = self._clock() - stage
                durations["audio_seconds"] = captured.duration_seconds
                durations["captured_frames"] = captured.frame_count
                durations["fixed_capture_boundary_reached"] = True
                self._raise_if_cancelled()

                self._transition(VoiceInteractionState.DETECTING_SPEECH)
                stage = self._clock()
                utterances = []
                events = []
                framer = AudioFramer()
                self._detector.reset()
                self._segmenter.reset()
                try:
                    windows = (*framer.push(captured), *framer.finish())
                    for window in windows:
                        result = self._segmenter.accept(window, self._detector.evaluate(window))
                        events.extend(result.events)
                        utterances.extend(result.utterances)
                    final = self._segmenter.finish()
                    events.extend(final.events)
                    utterances.extend(final.utterances)
                except Exception:
                    self._segmenter.discard()
                    raise
                durations["vad_seconds"] = self._clock() - stage
                durations["vad_utterance_count"] = len(utterances)
                discarded = tuple(
                    event for event in events if event.type is SpeechEventType.UTTERANCE_DISCARDED
                )
                durations["vad_discarded_count"] = len(discarded)
                self._raise_if_cancelled()
                if not utterances:
                    durations["insufficient_speech_confirmation"] = any(
                        event.utterance_id is None for event in discarded
                    )
                    return self._result(VoiceInteractionStatus.NO_SPEECH, started, durations)
                utterance = utterances[0]
            else:
                utterance = request.utterance
                durations["audio_seconds"] = utterance.duration_seconds

            _record_utterance_metrics(
                durations,
                utterance,
                fixed_capture_boundary=request.utterance is None,
            )

            self._transition(VoiceInteractionState.TRANSCRIBING)
            stage = self._clock()
            recognition = await self._recognizer.recognize(
                SpeechRecognitionRequest(utterance.audio)
            )
            durations["recognition_seconds"] = self._clock() - stage
            _record_stt_metrics(durations, utterance, recognition)
            self._raise_if_cancelled()
            if recognition.status is not SpeechRecognitionStatus.TRANSCRIBED:
                return self._result(
                    VoiceInteractionStatus.NO_TRANSCRIPTION,
                    started,
                    durations,
                    recognition=recognition,
                )
            transcript = recognition.text.strip()
            if not transcript:
                return self._result(
                    VoiceInteractionStatus.NO_TRANSCRIPTION,
                    started,
                    durations,
                    recognition=recognition,
                )

            self._transition(VoiceInteractionState.THINKING)
            stage = self._clock()
            try:
                core_result = await self._core.generate(
                    request.session_id,
                    transcript,
                    model=request.model,
                    effort=request.effort,
                    authorization=request.authorization,
                    selected_tools=request.selected_tools,
                )
            except (KosmosError, ValueError) as error:
                durations["core_seconds"] = self._clock() - stage
                return self._result(
                    VoiceInteractionStatus.CORE_FAILED,
                    started,
                    durations,
                    transcript=transcript,
                    recognition=recognition,
                    failure=str(error),
                )
            durations["core_seconds"] = self._clock() - stage
            self._raise_if_cancelled()
            if core_result.status is not OrchestrationStatus.COMPLETED or not core_result.content:
                return self._result(
                    VoiceInteractionStatus.CORE_FAILED,
                    started,
                    durations,
                    transcript=transcript,
                    core=core_result,
                    failure=core_result.failure,
                )
            response = core_result.content
            if not request.synthesize:
                return self._result(
                    VoiceInteractionStatus.COMPLETED,
                    started,
                    durations,
                    transcript=transcript,
                    response=response,
                    recognition=recognition,
                    core=core_result,
                )

            self._transition(VoiceInteractionState.SYNTHESIZING)
            stage = self._clock()
            synthesis = await self._synthesizer.synthesize(
                SpeechSynthesisRequest(
                    prepare_text(response),
                    SpeechVoice(self._voice_identifier),
                    self._synthesis_settings,
                )
            )
            durations["synthesis_seconds"] = self._clock() - stage
            self._raise_if_cancelled()
            if not request.play_audio:
                return self._result(
                    VoiceInteractionStatus.COMPLETED,
                    started,
                    durations,
                    transcript=transcript,
                    response=response,
                    recognition=recognition,
                    core=core_result,
                    synthesis=synthesis,
                )

            self._transition(VoiceInteractionState.SPEAKING)
            output = apply_output_gain(synthesis.audio, self._speech_output_gain)
            if self._stereo_output:
                output = mono_to_stereo(output)
            stage = self._clock()
            played = await self._run_blocking(
                self._playback.play, output, device=self._output_device
            )
            durations["playback_seconds"] = self._clock() - stage
            if not played or self._cancel_requested:
                if self._cancel_requested:
                    raise asyncio.CancelledError
                raise AudioPlaybackError("Synthesized audio playback was interrupted")

            return self._result(
                VoiceInteractionStatus.COMPLETED,
                started,
                durations,
                transcript=transcript,
                response=response,
                recognition=recognition,
                core=core_result,
                synthesis=synthesis,
            )
        except asyncio.CancelledError:
            return self._result(
                VoiceInteractionStatus.CANCELLED,
                started,
                durations,
                transcript=transcript,
                response=response,
                recognition=recognition,
                core=core_result,
                synthesis=synthesis,
            )
        except (AudioCaptureError, AudioConfigurationError, VoiceActivityError) as error:
            return self._result(
                VoiceInteractionStatus.CONFIGURATION_FAILED,
                started,
                durations,
                failure=str(error),
            )
        except SpeechRecognitionError as error:
            return self._result(
                VoiceInteractionStatus.RECOGNITION_FAILED,
                started,
                durations,
                failure=str(error),
            )
        except SpeechSynthesisError as error:
            return self._result(
                VoiceInteractionStatus.SYNTHESIS_FAILED,
                started,
                durations,
                transcript=transcript,
                response=response,
                recognition=recognition,
                core=core_result,
                failure=str(error),
            )
        except AudioPlaybackError as error:
            return self._result(
                VoiceInteractionStatus.PLAYBACK_FAILED,
                started,
                durations,
                transcript=transcript,
                response=response,
                recognition=recognition,
                core=core_result,
                synthesis=synthesis,
                failure=str(error),
            )
        finally:
            self._segmenter.reset()
            self._transition(VoiceInteractionState.IDLE)

    def _raise_if_cancelled(self) -> None:
        if self._cancel_requested:
            raise asyncio.CancelledError

    async def _run_blocking(
        self, operation: Callable[..., object], *arguments: object, **values: object
    ) -> object:
        """Keep ownership until an uninterruptible native call actually returns."""

        worker = asyncio.create_task(asyncio.to_thread(operation, *arguments, **values))
        try:
            return await asyncio.shield(worker)
        except asyncio.CancelledError:
            await asyncio.shield(worker)
            raise

    def _transition(self, state: VoiceInteractionState) -> None:
        self._state = state
        if self._observer is not None:
            self._observer(state)

    def _result(
        self,
        status: VoiceInteractionStatus,
        started: float,
        durations: dict[str, object],
        **values: object,
    ) -> VoiceInteractionResult:
        state = (
            VoiceInteractionState.COMPLETED
            if status is VoiceInteractionStatus.COMPLETED
            else VoiceInteractionState.CANCELLED
            if status is VoiceInteractionStatus.CANCELLED
            else VoiceInteractionState.ERROR
        )
        self._transition(state)
        metrics = VoiceInteractionMetrics(self._clock() - started, **durations)
        return VoiceInteractionResult(status=status, state=state, metrics=metrics, **values)


def _record_utterance_metrics(
    metrics: dict[str, object],
    utterance: Utterance,
    *,
    fixed_capture_boundary: bool,
) -> None:
    metrics["utterance_frames"] = utterance.audio.frame_count
    metrics["speech_frames"] = utterance.speech_end_frame - utterance.speech_start_frame
    metrics["pre_roll_frames"] = utterance.speech_start_frame - utterance.start_frame
    metrics["post_roll_frames"] = utterance.end_frame - utterance.speech_end_frame
    metrics["utterance_end_reason"] = utterance.end_reason
    metrics["speech_reached_capture_boundary"] = (
        fixed_capture_boundary
        and utterance.end_reason is UtteranceEndReason.STREAM_ENDED
        and utterance.speech_end_frame == utterance.end_frame
    )


def _record_stt_metrics(
    metrics: dict[str, object],
    utterance: Utterance,
    recognition: SpeechRecognitionResult,
) -> None:
    segments = recognition.segments
    metrics["stt_segment_count"] = len(segments)
    last_segment_end = segments[-1].end_seconds if segments else None
    metrics["stt_last_segment_end_seconds"] = last_segment_end
    speech_end_seconds = (utterance.speech_end_frame - utterance.start_frame) / 16_000
    speech_start_seconds = (utterance.speech_start_frame - utterance.start_frame) / 16_000
    compared_end = last_segment_end if last_segment_end is not None else speech_start_seconds
    metrics["stt_trailing_speech_gap_seconds"] = max(0.0, speech_end_seconds - compared_end)
