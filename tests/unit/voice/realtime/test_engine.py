import asyncio
from array import array
from uuid import uuid4

import pytest

from kosmos.voice.audio import AudioChunk, AudioFormat, CapturedAudioChunk
from kosmos.voice.exceptions import AudioConfigurationError
from kosmos.voice.orchestration import ActivationMode, VoiceInteractionRequest
from kosmos.voice.realtime import RealTimeSessionState, RealTimeVoiceSession, RealTimeVoiceSettings
from kosmos.voice.vad import (
    SegmentationResult,
    SpeechEvent,
    SpeechEventType,
    Utterance,
    UtteranceEndReason,
    VoiceActivityResult,
)
from kosmos.voice.wakeword import WakeWordDetection, WakeWordResult

FORMAT = AudioFormat(16_000, 1)


class FakeCapture:
    def __init__(self, packets: list[CapturedAudioChunk]) -> None:
        self.packets = packets
        self.index = 0
        self.start_count = 0
        self.stop_count = 0
        self.active = False

    def start(self, **_values: object) -> None:
        assert not self.active
        self.active = True
        self.start_count += 1

    def read(self) -> CapturedAudioChunk:
        assert self.active
        packet = self.packets[self.index]
        self.index += 1
        return packet

    def stop(self) -> bool:
        if not self.active:
            return False
        self.active = False
        self.stop_count += 1
        return True

    def close(self) -> None:
        self.stop()


class FakeDetector:
    def __init__(self) -> None:
        self.reset_count = 0

    def reset(self) -> None:
        self.reset_count += 1

    def evaluate(self, window: object) -> VoiceActivityResult:
        return VoiceActivityResult(1.0, window.start_frame, window.audio.frame_count, 0.001)


class ImmediateSegmenter:
    def __init__(self) -> None:
        self.identifier = 0
        self.discard_count = 0

    def reset(self) -> None:
        pass

    def accept(self, window: object, _activity: object) -> SegmentationResult:
        self.identifier += 1
        utterance = Utterance(
            self.identifier,
            window.audio,
            window.start_frame,
            window.end_frame,
            window.start_frame,
            window.end_frame,
            UtteranceEndReason.SILENCE,
        )
        return SegmentationResult(
            events=(
                SpeechEvent(
                    SpeechEventType.SPEECH_STARTED,
                    window.start_frame,
                    self.identifier,
                ),
                SpeechEvent(
                    SpeechEventType.UTTERANCE_COMPLETED,
                    window.end_frame,
                    self.identifier,
                    UtteranceEndReason.SILENCE,
                ),
            ),
            utterances=(utterance,),
        )

    def finish(self) -> SegmentationResult:
        return SegmentationResult()

    def discard(self) -> SegmentationResult:
        self.discard_count += 1
        return SegmentationResult()


class LongSpeechSegmenter:
    def __init__(self, required_windows: int) -> None:
        self.required_windows = required_windows
        self.audio = bytearray()
        self.window_count = 0

    def reset(self) -> None:
        self.audio.clear()
        self.window_count = 0

    def accept(self, window: object, _activity: object) -> SegmentationResult:
        self.audio.extend(window.audio.data)
        self.window_count += 1
        events = ()
        if self.window_count == 1:
            events = (SpeechEvent(SpeechEventType.SPEECH_STARTED, 0, 1),)
        if self.window_count < self.required_windows:
            return SegmentationResult(events=events)

        audio = AudioChunk(bytes(self.audio), FORMAT)
        utterance = Utterance(
            1,
            audio,
            0,
            audio.frame_count,
            0,
            audio.frame_count,
            UtteranceEndReason.MAX_DURATION,
        )
        return SegmentationResult(events=events, utterances=(utterance,))

    def finish(self) -> SegmentationResult:
        return SegmentationResult()

    def discard(self) -> SegmentationResult:
        return SegmentationResult()


class FakePipeline:
    def __init__(self) -> None:
        self.requests: list[VoiceInteractionRequest] = []
        self.cancel_count = 0

    async def interact(self, request: VoiceInteractionRequest) -> object:
        self.requests.append(request)
        return object()

    def cancel(self) -> bool:
        self.cancel_count += 1
        return True


class CaptureAwarePipeline(FakePipeline):
    def __init__(self, capture: FakeCapture) -> None:
        super().__init__()
        self.capture = capture
        self.capture_states: list[bool] = []

    async def interact(self, request: VoiceInteractionRequest) -> object:
        self.capture_states.append(self.capture.active)
        return await super().interact(request)


class BlockingPipeline(FakePipeline):
    def __init__(self) -> None:
        super().__init__()
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def interact(self, request: VoiceInteractionRequest) -> object:
        self.requests.append(request)
        self.started.set()
        await self.release.wait()
        return object()


class FakeWakeWordDetector:
    def reset(self) -> None:
        pass

    def evaluate(self, window: object) -> WakeWordResult:
        return WakeWordResult(0.9, window.start_frame, window.end_frame, 0.001, True)


class ImmediateActivationPolicy:
    def reset(self) -> None:
        pass

    def accept(self, result: WakeWordResult) -> WakeWordDetection:
        return WakeWordDetection("Kosmos", "fake", result.score, result.end_frame)


def _packet(frames: int, start: int = 0, *, discontinuity: bool = False) -> CapturedAudioChunk:
    audio = AudioChunk(array("h", [1] * frames).tobytes(), FORMAT)
    return CapturedAudioChunk(audio, start, discontinuity)


def _request() -> VoiceInteractionRequest:
    return VoiceInteractionRequest(uuid4(), "fake", 1.0, play_audio=False)


def test_manual_session_processes_endpointed_audio_without_bounded_recapture() -> None:
    capture = FakeCapture([_packet(512)])
    pipeline = FakePipeline()
    states = []
    session = RealTimeVoiceSession(
        settings=RealTimeVoiceSettings(enabled=True),
        capture=capture,
        detector=FakeDetector(),
        segmenter=ImmediateSegmenter(),
        pipeline=pipeline,
        input_format=FORMAT,
        block_size=512,
        state_observer=states.append,
    )

    result = asyncio.run(session.run(_request()))

    assert result.state is RealTimeSessionState.CLOSED
    assert result.metrics.interaction_count == 1
    assert result.metrics.capture_blocks == 1
    assert pipeline.requests[0].utterance is not None
    assert capture.start_count == capture.stop_count == 1
    assert RealTimeSessionState.CAPTURING_SPEECH in states
    assert RealTimeSessionState.PROCESSING in states


def test_follow_up_restarts_capture_and_reuses_original_core_session() -> None:
    capture = FakeCapture([_packet(512), _packet(512)])
    pipeline = FakePipeline()
    request = _request()
    session = RealTimeVoiceSession(
        settings=RealTimeVoiceSettings(
            enabled=True,
            follow_up_enabled=True,
            post_playback_recovery_seconds=0,
        ),
        capture=capture,
        detector=FakeDetector(),
        segmenter=ImmediateSegmenter(),
        pipeline=pipeline,
        input_format=FORMAT,
        block_size=512,
    )

    result = asyncio.run(session.run(request, max_interactions=2))

    assert result.metrics.interaction_count == 2
    assert capture.start_count == capture.stop_count == 2
    assert [item.session_id for item in pipeline.requests] == [
        request.session_id,
        request.session_id,
    ]


def test_half_duplex_gating_discards_recovery_audio_before_follow_up() -> None:
    capture = FakeCapture([_packet(512), _packet(512), _packet(512, 512)])
    pipeline = CaptureAwarePipeline(capture)
    segmenter = ImmediateSegmenter()
    session = RealTimeVoiceSession(
        settings=RealTimeVoiceSettings(
            enabled=True,
            follow_up_enabled=True,
            post_playback_recovery_seconds=0.032,
        ),
        capture=capture,
        detector=FakeDetector(),
        segmenter=segmenter,
        pipeline=pipeline,
        input_format=FORMAT,
        block_size=512,
    )

    result = asyncio.run(session.run(_request(), max_interactions=2))

    assert result.metrics.interaction_count == 2
    assert pipeline.capture_states == [False, False]
    assert segmenter.identifier == 2


def test_recovery_discards_only_the_configured_prefix_of_a_crossing_block() -> None:
    capture = FakeCapture([_packet(512), _packet(768)])
    pipeline = FakePipeline()
    session = RealTimeVoiceSession(
        settings=RealTimeVoiceSettings(
            enabled=True,
            follow_up_enabled=True,
            post_playback_recovery_seconds=0.016,
        ),
        capture=capture,
        detector=FakeDetector(),
        segmenter=ImmediateSegmenter(),
        pipeline=pipeline,
        input_format=FORMAT,
        block_size=768,
    )

    result = asyncio.run(session.run(_request(), max_interactions=2))

    assert result.metrics.interaction_count == 2
    assert result.metrics.recovery_discarded_frames == 256
    assert pipeline.requests[1].utterance is not None
    assert pipeline.requests[1].utterance.audio.frame_count == 512


def test_initial_speech_timeout_stops_counting_after_speech_confirmation() -> None:
    window_count = 34
    capture = FakeCapture([_packet(512, index * 512) for index in range(window_count)])
    pipeline = FakePipeline()
    session = RealTimeVoiceSession(
        settings=RealTimeVoiceSettings(
            enabled=True,
            initial_speech_timeout_seconds=1.0,
        ),
        capture=capture,
        detector=FakeDetector(),
        segmenter=LongSpeechSegmenter(window_count),
        pipeline=pipeline,
        input_format=FORMAT,
        block_size=512,
    )

    result = asyncio.run(session.run(_request()))

    assert result.metrics.interaction_count == 1
    assert result.metrics.captured_frames == window_count * 512


def test_manual_interruption_is_idempotent_while_processing() -> None:
    pipeline = BlockingPipeline()
    session = RealTimeVoiceSession(
        settings=RealTimeVoiceSettings(enabled=True),
        capture=FakeCapture([_packet(512)]),
        detector=FakeDetector(),
        segmenter=ImmediateSegmenter(),
        pipeline=pipeline,
        input_format=FORMAT,
        block_size=512,
    )

    async def scenario() -> None:
        task = asyncio.create_task(session.run(_request()))
        await pipeline.started.wait()
        assert session.interrupt() is True
        assert session.interrupt() is False
        pipeline.release.set()
        await task

    asyncio.run(scenario())

    assert pipeline.cancel_count == 1


def test_wake_word_mode_requires_readiness_and_hands_off_immediate_audio() -> None:
    settings = RealTimeVoiceSettings(
        enabled=True,
        activation_mode=ActivationMode.WAKE_WORD,
    )
    values = {
        "settings": settings,
        "capture": FakeCapture([_packet(1_280)]),
        "detector": FakeDetector(),
        "segmenter": ImmediateSegmenter(),
        "pipeline": FakePipeline(),
        "input_format": FORMAT,
        "block_size": 1_280,
    }
    with pytest.raises(AudioConfigurationError, match="requires"):
        RealTimeVoiceSession(**values)

    pipeline = FakePipeline()
    values.update(
        pipeline=pipeline,
        wake_word_detector=FakeWakeWordDetector(),
        activation_policy=ImmediateActivationPolicy(),
    )
    session = RealTimeVoiceSession(**values)

    result = asyncio.run(session.run(_request()))

    assert result.metrics.interaction_count == 1
    assert pipeline.requests[0].wake_word_detection is not None
    assert pipeline.requests[0].utterance is not None


def test_discontinuity_resets_processors_before_accepting_later_audio() -> None:
    detector = FakeDetector()
    segmenter = ImmediateSegmenter()
    capture = FakeCapture([_packet(256, discontinuity=True), _packet(512, 256)])
    session = RealTimeVoiceSession(
        settings=RealTimeVoiceSettings(enabled=True),
        capture=capture,
        detector=detector,
        segmenter=segmenter,
        pipeline=FakePipeline(),
        input_format=FORMAT,
        block_size=512,
    )

    result = asyncio.run(session.run(_request()))

    assert result.metrics.discontinuity_count == 1
    assert segmenter.discard_count == 1
    assert detector.reset_count >= 2


def test_acoustic_barge_in_is_explicitly_rejected_until_validated() -> None:
    with pytest.raises(AudioConfigurationError, match="experimental"):
        RealTimeVoiceSession(
            settings=RealTimeVoiceSettings(enabled=True, acoustic_barge_in_enabled=True),
            capture=FakeCapture([]),
            detector=FakeDetector(),
            segmenter=ImmediateSegmenter(),
            pipeline=FakePipeline(),
            input_format=FORMAT,
        )
