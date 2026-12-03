"""Deterministic lifecycle for explicitly enabled real-time voice sessions."""

import asyncio
import math
import time
from collections import deque
from collections.abc import Callable
from dataclasses import replace

from kosmos.voice.audio import AudioChunk, AudioFormat, CapturedAudioChunk, ContinuousAudioCapture
from kosmos.voice.exceptions import AudioCaptureError, AudioConfigurationError, VoiceError
from kosmos.voice.orchestration import (
    ActivationMode,
    VoiceInteractionRequest,
    VoiceInteractionResult,
    VoiceOrchestrator,
)
from kosmos.voice.realtime.config import RealTimeVoiceSettings
from kosmos.voice.realtime.framing import RealTimeAudioDistributor
from kosmos.voice.realtime.models import (
    RealTimeSessionMetrics,
    RealTimeSessionResult,
    RealTimeSessionState,
)
from kosmos.voice.vad import (
    AudioWindow,
    SegmentationResult,
    SpeechEventType,
    SpeechSegmenter,
    Utterance,
    VoiceActivityDetector,
)
from kosmos.voice.wakeword import (
    WakeWordActivationPolicy,
    WakeWordDetection,
    WakeWordDetector,
)

StateObserver = Callable[[RealTimeSessionState], None]


_ALLOWED_TRANSITIONS = {
    RealTimeSessionState.DISABLED: {
        RealTimeSessionState.LISTENING,
        RealTimeSessionState.WAITING_FOR_ACTIVATION,
        RealTimeSessionState.ERROR,
        RealTimeSessionState.CLOSED,
    },
    RealTimeSessionState.WAITING_FOR_ACTIVATION: {
        RealTimeSessionState.LISTENING,
        RealTimeSessionState.CANCELLED,
        RealTimeSessionState.ERROR,
        RealTimeSessionState.CLOSED,
    },
    RealTimeSessionState.LISTENING: {
        RealTimeSessionState.CAPTURING_SPEECH,
        RealTimeSessionState.PROCESSING,
        RealTimeSessionState.WAITING_FOR_ACTIVATION,
        RealTimeSessionState.CANCELLED,
        RealTimeSessionState.ERROR,
        RealTimeSessionState.CLOSED,
    },
    RealTimeSessionState.CAPTURING_SPEECH: {
        RealTimeSessionState.LISTENING,
        RealTimeSessionState.PROCESSING,
        RealTimeSessionState.WAITING_FOR_ACTIVATION,
        RealTimeSessionState.CANCELLED,
        RealTimeSessionState.ERROR,
        RealTimeSessionState.CLOSED,
    },
    RealTimeSessionState.PROCESSING: {
        RealTimeSessionState.FOLLOW_UP,
        RealTimeSessionState.WAITING_FOR_ACTIVATION,
        RealTimeSessionState.INTERRUPTING,
        RealTimeSessionState.CANCELLED,
        RealTimeSessionState.ERROR,
        RealTimeSessionState.CLOSED,
    },
    RealTimeSessionState.FOLLOW_UP: {
        RealTimeSessionState.CAPTURING_SPEECH,
        RealTimeSessionState.PROCESSING,
        RealTimeSessionState.WAITING_FOR_ACTIVATION,
        RealTimeSessionState.CANCELLED,
        RealTimeSessionState.ERROR,
        RealTimeSessionState.CLOSED,
    },
    RealTimeSessionState.INTERRUPTING: {
        RealTimeSessionState.CANCELLED,
        RealTimeSessionState.FOLLOW_UP,
        RealTimeSessionState.WAITING_FOR_ACTIVATION,
        RealTimeSessionState.CLOSED,
    },
    RealTimeSessionState.CANCELLED: {RealTimeSessionState.CLOSED},
    RealTimeSessionState.ERROR: {RealTimeSessionState.CLOSED},
    RealTimeSessionState.CLOSED: set(),
}


class RealTimeVoiceSession:
    """Own one capture stream and serialize endpointed utterances through Stage 02.6."""

    def __init__(
        self,
        *,
        settings: RealTimeVoiceSettings,
        capture: ContinuousAudioCapture,
        detector: VoiceActivityDetector,
        segmenter: SpeechSegmenter,
        pipeline: VoiceOrchestrator,
        input_format: AudioFormat,
        input_device: int | None = None,
        block_size: int = 1_024,
        wake_word_detector: WakeWordDetector | None = None,
        activation_policy: WakeWordActivationPolicy | None = None,
        state_observer: StateObserver | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if input_format != AudioFormat(16_000, 1):
            raise AudioConfigurationError(
                "Real-time interaction requires mono 16000 Hz signed 16-bit PCM"
            )
        if isinstance(block_size, bool) or not isinstance(block_size, int) or block_size <= 0:
            raise AudioConfigurationError("Real-time capture block size must be positive")
        if settings.acoustic_barge_in_enabled:
            raise AudioConfigurationError(
                "Acoustic barge-in is experimental and unavailable without acoustic validation"
            )
        if settings.activation_mode is ActivationMode.WAKE_WORD and (
            wake_word_detector is None or activation_policy is None
        ):
            raise AudioConfigurationError(
                "Wake-word mode requires an explicitly configured detector and activation policy"
            )

        self._settings = settings
        self._capture = capture
        self._detector = detector
        self._segmenter = segmenter
        self._pipeline = pipeline
        self._input_format = input_format
        self._input_device = input_device
        self._block_size = block_size
        self._wake_word_detector = wake_word_detector
        self._activation_policy = activation_policy
        self._observer = state_observer
        self._clock = clock
        self._distributor = RealTimeAudioDistributor()
        self._state = RealTimeSessionState.DISABLED
        self._stop_requested = False
        self._running = False
        self._capture_started_at: float | None = None
        self._capture_elapsed = 0.0
        self._captured_frames = 0
        self._capture_blocks = 0
        self._queue_high_water_mark = 0
        self._recovery_discarded_frames = 0
        self._insufficient_speech_count = 0

    @property
    def state(self) -> RealTimeSessionState:
        return self._state

    async def run(
        self,
        request: VoiceInteractionRequest,
        *,
        max_interactions: int = 1,
    ) -> RealTimeSessionResult:
        if self._running:
            raise AudioCaptureError("A real-time voice session is already active")
        if self._state is not RealTimeSessionState.DISABLED:
            raise AudioCaptureError("A closed real-time voice session cannot be restarted")
        if not self._settings.enabled:
            raise AudioConfigurationError(
                "Real-time voice is disabled; set KOSMOS_VOICE_REALTIME_ENABLED=true explicitly"
            )
        if isinstance(max_interactions, bool) or not 1 <= max_interactions <= 100:
            raise AudioConfigurationError("Maximum interactions must be from 1 to 100")

        self._running = True
        self._stop_requested = False
        interactions: list[VoiceInteractionResult] = []
        failure = None
        try:
            self._prepare_processors()
            await self._start_capture()
            active = self._settings.activation_mode is ActivationMode.MANUAL
            self._transition(
                RealTimeSessionState.LISTENING
                if active
                else RealTimeSessionState.WAITING_FOR_ACTIVATION
            )
            activation_frames = 0
            follow_up = False
            recovery_frames = 0
            detection: WakeWordDetection | None = None
            pre_roll = deque[AudioWindow](maxlen=self._handoff_window_count())

            while not self._stop_requested:
                captured = await asyncio.to_thread(self._capture.read)
                self._captured_frames += captured.audio.frame_count
                self._capture_blocks += 1
                if recovery_frames:
                    discarded_frames = min(recovery_frames, captured.audio.frame_count)
                    recovery_frames -= discarded_frames
                    self._recovery_discarded_frames += discarded_frames
                    captured = self._discard_recovery_prefix(captured, discarded_frames)
                    if captured is None:
                        continue

                frames = self._distributor.push(captured)
                self._queue_high_water_mark = max(
                    self._queue_high_water_mark, self._distributor.pending_frames
                )

                if frames.discontinuity:
                    self._reset_after_discontinuity()
                    pre_roll.clear()
                    activation_frames = 0
                    continue
                if not active:
                    pre_roll.extend(frames.vad)
                    detection = await self._detect_activation(frames.wake_word)
                    if detection is None:
                        continue
                    active = True
                    activation_frames = 0
                    self._segmenter.reset()
                    self._detector.reset()
                    self._transition(RealTimeSessionState.LISTENING)
                    utterance = await self._accept_vad_windows(tuple(pre_roll))
                    pre_roll.clear()
                else:
                    utterance = await self._accept_vad_windows(frames.vad)

                activation_frames += captured.audio.frame_count
                if utterance is None:
                    if self._state is RealTimeSessionState.CAPTURING_SPEECH:
                        continue
                    timeout = (
                        self._settings.follow_up_timeout_seconds
                        if follow_up
                        else self._settings.initial_speech_timeout_seconds
                    )
                    if activation_frames < round(timeout * self._input_format.sample_rate):
                        continue
                    self._record_segmentation(self._segmenter.discard())
                    if self._settings.activation_mode is ActivationMode.WAKE_WORD:
                        active = False
                        follow_up = False
                        detection = None
                        activation_frames = 0
                        self._transition(RealTimeSessionState.WAITING_FOR_ACTIVATION)
                        continue
                    break

                self._transition(RealTimeSessionState.PROCESSING)
                await self._stop_capture()
                interaction_request = replace(
                    request,
                    capture_duration_seconds=utterance.duration_seconds,
                    activation_mode=self._settings.activation_mode,
                    wake_word_detection=detection,
                    utterance=utterance,
                )
                result = await self._pipeline.interact(interaction_request)
                interactions.append(result)
                if self._stop_requested or len(interactions) >= max_interactions:
                    break

                if self._settings.follow_up_enabled:
                    active = True
                    follow_up = True
                elif self._settings.activation_mode is ActivationMode.WAKE_WORD:
                    active = False
                    follow_up = False
                else:
                    break

                self._prepare_processors()
                await self._start_capture()
                recovery_frames = round(
                    self._settings.post_playback_recovery_seconds * self._input_format.sample_rate
                )
                activation_frames = 0
                detection = None
                self._transition(
                    RealTimeSessionState.FOLLOW_UP
                    if follow_up
                    else RealTimeSessionState.WAITING_FOR_ACTIVATION
                )
            if self._stop_requested:
                self._transition(RealTimeSessionState.CANCELLED)
        except asyncio.CancelledError:
            self._transition(RealTimeSessionState.CANCELLED)
        except VoiceError as error:
            if self._stop_requested:
                self._transition(RealTimeSessionState.CANCELLED)
            else:
                failure = str(error)
                self._transition(RealTimeSessionState.ERROR)
        finally:
            await self._stop_capture()
            if self._state not in {
                RealTimeSessionState.CANCELLED,
                RealTimeSessionState.ERROR,
                RealTimeSessionState.CLOSED,
            }:
                self._transition(RealTimeSessionState.CLOSED)
            self._running = False

        return RealTimeSessionResult(
            self._state,
            tuple(interactions),
            RealTimeSessionMetrics(
                capture_seconds=self._capture_elapsed,
                captured_frames=self._captured_frames,
                capture_blocks=self._capture_blocks,
                queue_high_water_mark=self._queue_high_water_mark,
                discontinuity_count=self._distributor.discontinuity_count,
                interaction_count=len(interactions),
                recovery_discarded_frames=self._recovery_discarded_frames,
                insufficient_speech_count=self._insufficient_speech_count,
                vad_residual_frames=self._distributor.vad_pending_frames,
            ),
            failure,
        )

    def interrupt(self) -> bool:
        """Request cooperative processing cancellation and immediate playback stop."""

        if self._state is not RealTimeSessionState.PROCESSING:
            return False
        accepted = self._pipeline.cancel()
        if accepted:
            self._transition(RealTimeSessionState.INTERRUPTING)
        return accepted

    def cancel(self) -> bool:
        if not self._running or self._stop_requested:
            return False
        self._stop_requested = True
        self._pipeline.cancel()
        self._capture.stop()
        return True

    async def close(self) -> None:
        self.cancel()
        await self._stop_capture()
        if self._state is not RealTimeSessionState.CLOSED:
            self._transition(RealTimeSessionState.CLOSED)

    async def _accept_vad_windows(self, windows: tuple[AudioWindow, ...]) -> Utterance | None:
        for window in windows:
            activity = await asyncio.to_thread(self._detector.evaluate, window)
            segmented = self._segmenter.accept(window, activity)
            self._record_segmentation(segmented)
            if any(
                event.type is SpeechEventType.SPEECH_STARTED for event in segmented.events
            ) and self._state in {
                RealTimeSessionState.LISTENING,
                RealTimeSessionState.FOLLOW_UP,
            }:
                self._transition(RealTimeSessionState.CAPTURING_SPEECH)
            if segmented.utterances:
                return segmented.utterances[0]
        return None

    async def _detect_activation(self, windows: tuple[object, ...]) -> WakeWordDetection | None:
        detector = self._wake_word_detector
        policy = self._activation_policy
        if detector is None or policy is None:
            return None
        for window in windows:
            result = await asyncio.to_thread(detector.evaluate, window)
            detection = policy.accept(result)
            if detection is not None:
                return detection
        return None

    def _prepare_processors(self) -> None:
        self._distributor.reset()
        self._detector.reset()
        self._segmenter.reset()
        if self._wake_word_detector is not None:
            self._wake_word_detector.reset()
        if self._activation_policy is not None:
            self._activation_policy.reset()

    def _reset_after_discontinuity(self) -> None:
        self._detector.reset()
        self._record_segmentation(self._segmenter.discard())
        if self._wake_word_detector is not None:
            self._wake_word_detector.reset()
        if self._activation_policy is not None:
            self._activation_policy.reset()
        if self._state is RealTimeSessionState.CAPTURING_SPEECH:
            self._transition(RealTimeSessionState.LISTENING)

    def _discard_recovery_prefix(
        self,
        captured: CapturedAudioChunk,
        frame_count: int,
    ) -> CapturedAudioChunk | None:
        byte_count = frame_count * captured.audio.format.bytes_per_frame
        prefix = CapturedAudioChunk(
            AudioChunk(captured.audio.data[:byte_count], captured.audio.format),
            captured.start_frame,
            captured.discontinuity,
        )
        self._distributor.discard(prefix)
        if frame_count == captured.audio.frame_count:
            return None

        suffix = AudioChunk(captured.audio.data[byte_count:], captured.audio.format)
        return CapturedAudioChunk(suffix, prefix.end_frame)

    def _record_segmentation(self, result: SegmentationResult) -> None:
        self._insufficient_speech_count += sum(
            event.type is SpeechEventType.UTTERANCE_DISCARDED and event.utterance_id is None
            for event in result.events
        )

    async def _start_capture(self) -> None:
        await asyncio.to_thread(
            self._capture.start,
            audio_format=self._input_format,
            device=self._input_device,
            block_size=self._block_size,
        )
        self._capture_started_at = self._clock()

    async def _stop_capture(self) -> None:
        if self._capture_started_at is None:
            return
        try:
            await asyncio.to_thread(self._capture.stop)
        finally:
            self._capture_elapsed += self._clock() - self._capture_started_at
            self._capture_started_at = None

    def _handoff_window_count(self) -> int:
        return max(1, math.ceil(self._settings.wake_word_handoff_seconds / 0.032))

    def _transition(self, state: RealTimeSessionState) -> None:
        if state is self._state:
            return
        if state not in _ALLOWED_TRANSITIONS[self._state]:
            raise RuntimeError(f"Invalid real-time voice transition: {self._state} -> {state}")
        self._state = state
        if self._observer is not None:
            self._observer(state)
