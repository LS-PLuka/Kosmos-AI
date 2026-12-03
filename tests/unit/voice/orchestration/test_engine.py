import asyncio
from array import array
from uuid import uuid4

import pytest

from kosmos.core.orchestration import (
    OrchestrationMetrics,
    OrchestrationResult,
    OrchestrationStatus,
)
from kosmos.voice.audio import AudioChunk, AudioFormat
from kosmos.voice.exceptions import (
    AudioPlaybackError,
    SpeechRecognitionError,
    SpeechSynthesisError,
)
from kosmos.voice.orchestration import (
    ActivationMode,
    VoiceInteractionBusyError,
    VoiceInteractionRequest,
    VoiceInteractionState,
    VoiceInteractionStatus,
    VoiceOrchestrator,
)
from kosmos.voice.stt import (
    SpeechRecognitionMetrics,
    SpeechRecognitionResult,
    SpeechRecognitionStatus,
    TranscriptionSegment,
)
from kosmos.voice.tts import SpeechSynthesisMetrics, SpeechSynthesisResult
from kosmos.voice.vad import SegmentationResult, Utterance, UtteranceEndReason, VADSettings
from kosmos.voice.vad.models import VoiceActivityResult
from kosmos.voice.vad.segmentation import DeterministicSpeechSegmenter
from kosmos.voice.wakeword.models import WakeWordDetection

FORMAT = AudioFormat(16_000, 1)
PCM = AudioChunk(array("h", [1] * 1_024).tobytes(), FORMAT)
SESSION_ID = uuid4()


class FakeCapture:
    def capture(self, **_values: object) -> AudioChunk:
        return PCM


class BlockingCapture(FakeCapture):
    def __init__(self) -> None:
        self.started = False
        self.release = asyncio.Event()

    def capture(self, **_values: object) -> AudioChunk:
        self.started = True
        while not self.release.is_set():
            pass
        return PCM


class FakeDetector:
    def reset(self) -> None:
        pass

    def evaluate(self, window: object) -> VoiceActivityResult:
        return VoiceActivityResult(1.0, window.start_frame, window.audio.frame_count, 0.001)


class FakeSegmenter:
    def __init__(self, *, speech: bool = True) -> None:
        self.speech = speech
        self.audio = bytearray()

    def reset(self) -> None:
        self.audio.clear()

    def accept(self, window: object, _activity: object) -> SegmentationResult:
        self.audio.extend(window.audio.data)
        return SegmentationResult()

    def finish(self) -> SegmentationResult:
        if not self.speech:
            return SegmentationResult()
        audio = AudioChunk(bytes(self.audio), FORMAT)
        utterance = Utterance(
            1,
            audio,
            0,
            audio.frame_count,
            0,
            audio.frame_count,
            UtteranceEndReason.STREAM_ENDED,
        )
        return SegmentationResult(utterances=(utterance,))

    def discard(self) -> SegmentationResult:
        self.audio.clear()
        return SegmentationResult()


class FakeRecognizer:
    def __init__(
        self,
        text: str = "hello",
        *,
        fail: bool = False,
        segment_end_ratio: float = 1.0,
    ) -> None:
        self.text = text
        self.fail = fail
        self.segment_end_ratio = segment_end_ratio

    async def recognize(self, request: object) -> SpeechRecognitionResult:
        if self.fail:
            raise SpeechRecognitionError("recognition failed")
        audio = request.audio
        status = (
            SpeechRecognitionStatus.TRANSCRIBED
            if self.text.strip()
            else SpeechRecognitionStatus.NO_TRANSCRIPTION
        )
        segments = (
            (
                TranscriptionSegment(
                    0.0,
                    audio.duration_seconds * self.segment_end_ratio,
                    self.text,
                    -0.1,
                    0.0,
                ),
            )
            if self.text.strip()
            else ()
        )
        metrics = SpeechRecognitionMetrics(
            "fake",
            "fake-model",
            "cpu",
            "int8",
            "pt",
            audio.duration_seconds,
            audio.frame_count,
            len(audio.data),
            0.0,
            0.01,
            0.01,
            len(segments),
            len(self.text),
            True,
        )
        return SpeechRecognitionResult(status, self.text, "pt", segments, metrics)


class FakeCore:
    def __init__(self, *, status: OrchestrationStatus = OrchestrationStatus.COMPLETED) -> None:
        self.inputs: list[str] = []
        self.requests: list[dict[str, object]] = []
        self.status = status

    async def generate(
        self, session_id: object, content: str, **values: object
    ) -> OrchestrationResult:
        self.inputs.append(content)
        self.requests.append(values)
        metrics = OrchestrationMetrics(0.01, 1, 1, 0, 0, 0, 0, values["effort"], False)
        return OrchestrationResult(
            session_id,
            values["model"],
            values["effort"],
            self.status,
            f"Resposta {len(self.inputs)}"
            if self.status is OrchestrationStatus.COMPLETED
            else None,
            (),
            metrics,
            "core failed" if self.status is not OrchestrationStatus.COMPLETED else None,
        )


class FakeSynthesizer:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.requests: list[object] = []

    async def synthesize(self, request: object) -> SpeechSynthesisResult:
        self.requests.append(request)
        if self.fail:
            raise SpeechSynthesisError("synthesis failed")
        metrics = SpeechSynthesisMetrics(
            "fake",
            request.voice.identifier,
            len(request.text),
            0.01,
            PCM.duration_seconds,
            16_000,
            PCM.frame_count,
            len(PCM.data),
        )
        return SpeechSynthesisResult(PCM, metrics)


class FakePlayback:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.played: AudioChunk | None = None

    def play(self, chunk: AudioChunk, **_values: object) -> bool:
        if self.fail:
            raise AudioPlaybackError("playback failed")
        self.played = chunk
        return True

    def stop(self) -> bool:
        return True


def _orchestrator(**values: object) -> tuple[VoiceOrchestrator, FakeCore, FakePlayback]:
    core = values.pop("core", FakeCore())
    playback = values.pop("playback", FakePlayback())
    orchestrator = VoiceOrchestrator(
        capture=values.pop("capture", FakeCapture()),
        detector=FakeDetector(),
        segmenter=values.pop("segmenter", FakeSegmenter()),
        recognizer=values.pop("recognizer", FakeRecognizer()),
        core=core,
        synthesizer=values.pop("synthesizer", FakeSynthesizer()),
        playback=playback,
        input_format=FORMAT,
        voice_identifier="fake-voice",
        **values,
    )
    return orchestrator, core, playback


def _request(**values: object) -> VoiceInteractionRequest:
    defaults = {"session_id": SESSION_ID, "model": "fake-model", "capture_duration_seconds": 1.0}
    defaults.update(values)
    return VoiceInteractionRequest(**defaults)


def test_complete_manual_interaction_preserves_pcm_at_neutral_default_gain() -> None:
    synthesizer = FakeSynthesizer()
    orchestrator, core, playback = _orchestrator(synthesizer=synthesizer)

    result = asyncio.run(orchestrator.interact(_request()))

    assert result.status is VoiceInteractionStatus.COMPLETED
    assert result.transcript == "hello"
    assert core.inputs == ["hello"]
    assert core.requests[0]["selected_tools"] == ()
    assert not core.requests[0]["authorization"].allowed_tools
    assert playback.played is not None
    assert array("h", playback.played.data)[0] == 1
    assert synthesizer.requests[0].settings.volume == 1.0
    assert result.metrics.capture_seconds is not None
    assert result.metrics.playback_seconds is not None
    assert orchestrator.state is VoiceInteractionState.IDLE


def test_wake_word_mode_requires_validated_event() -> None:
    orchestrator, core, _ = _orchestrator()
    missing = asyncio.run(orchestrator.interact(_request(activation_mode=ActivationMode.WAKE_WORD)))
    detection = WakeWordDetection("kosmos", "fake", 0.9, 16_000)
    accepted = asyncio.run(
        orchestrator.interact(
            _request(activation_mode=ActivationMode.WAKE_WORD, wake_word_detection=detection)
        )
    )

    assert missing.status is VoiceInteractionStatus.ACTIVATION_UNAVAILABLE
    assert accepted.status is VoiceInteractionStatus.COMPLETED
    assert core.inputs == ["hello"]


def test_no_speech_or_transcription_never_reaches_core() -> None:
    no_speech, core, _ = _orchestrator(segmenter=FakeSegmenter(speech=False))
    no_text, _, _ = _orchestrator(core=core, recognizer=FakeRecognizer(""))

    speech_result = asyncio.run(no_speech.interact(_request()))
    text_result = asyncio.run(no_text.interact(_request()))

    assert speech_result.status is VoiceInteractionStatus.NO_SPEECH
    assert text_result.status is VoiceInteractionStatus.NO_TRANSCRIPTION
    assert core.inputs == []


def test_bounded_capture_reports_unconfirmed_speech_separately_from_silence() -> None:
    segmenter = DeterministicSpeechSegmenter(VADSettings(min_speech_ms=160))
    orchestrator, _, _ = _orchestrator(segmenter=segmenter)

    result = asyncio.run(orchestrator.interact(_request()))

    assert result.status is VoiceInteractionStatus.NO_SPEECH
    assert result.metrics.captured_frames == PCM.frame_count
    assert result.metrics.vad_discarded_count == 1
    assert result.metrics.insufficient_speech_confirmation is True


def test_bounded_capture_reports_speech_reaching_the_fixed_boundary() -> None:
    segmenter = DeterministicSpeechSegmenter(VADSettings(min_speech_ms=32, pre_roll_ms=0))
    orchestrator, _, _ = _orchestrator(segmenter=segmenter)

    result = asyncio.run(orchestrator.interact(_request(play_audio=False)))

    assert result.status is VoiceInteractionStatus.COMPLETED
    assert result.metrics.utterance_end_reason is UtteranceEndReason.STREAM_ENDED
    assert result.metrics.fixed_capture_boundary_reached is True
    assert result.metrics.speech_reached_capture_boundary is True


def test_stt_metrics_expose_trailing_speech_timestamp_gap_without_text_content() -> None:
    recognizer = FakeRecognizer(segment_end_ratio=0.5)
    orchestrator, _, _ = _orchestrator(recognizer=recognizer)

    result = asyncio.run(orchestrator.interact(_request(play_audio=False)))

    assert result.status is VoiceInteractionStatus.COMPLETED
    assert result.metrics.stt_segment_count == 1
    assert result.metrics.stt_trailing_speech_gap_seconds == PCM.duration_seconds / 2


def test_recognition_and_core_failures_are_distinct() -> None:
    recognition_failure, _, _ = _orchestrator(recognizer=FakeRecognizer(fail=True))
    failed_core = FakeCore(status=OrchestrationStatus.INFERENCE_ERROR)
    core_failure, _, _ = _orchestrator(core=failed_core)

    recognition_result = asyncio.run(recognition_failure.interact(_request()))
    core_result = asyncio.run(core_failure.interact(_request()))

    assert recognition_result.status is VoiceInteractionStatus.RECOGNITION_FAILED
    assert core_result.status is VoiceInteractionStatus.CORE_FAILED
    assert core_result.transcript == "hello"


@pytest.mark.parametrize(
    ("synthesizer", "playback", "status"),
    [
        (FakeSynthesizer(fail=True), FakePlayback(), VoiceInteractionStatus.SYNTHESIS_FAILED),
        (FakeSynthesizer(), FakePlayback(fail=True), VoiceInteractionStatus.PLAYBACK_FAILED),
    ],
)
def test_audio_failure_preserves_committed_core_result(
    synthesizer: FakeSynthesizer,
    playback: FakePlayback,
    status: VoiceInteractionStatus,
) -> None:
    orchestrator, core, _ = _orchestrator(synthesizer=synthesizer, playback=playback)

    result = asyncio.run(orchestrator.interact(_request()))

    assert result.status is status
    assert result.response == "Resposta 1"
    assert result.core is not None
    assert core.inputs == ["hello"]


def test_context_session_is_reused_across_interactions() -> None:
    orchestrator, core, _ = _orchestrator()

    first = asyncio.run(orchestrator.interact(_request(play_audio=False)))
    second = asyncio.run(orchestrator.interact(_request(play_audio=False)))

    assert first.response == "Resposta 1"
    assert second.response == "Resposta 2"
    assert core.inputs == ["hello", "hello"]


def test_endpointed_utterance_skips_capture_and_vad_but_preserves_pipeline() -> None:
    class UnexpectedCapture:
        def capture(self, **_values: object) -> AudioChunk:
            raise AssertionError("bounded capture must not run")

    utterance = Utterance(
        1,
        PCM,
        0,
        PCM.frame_count,
        0,
        PCM.frame_count,
        UtteranceEndReason.SILENCE,
    )
    orchestrator, core, _ = _orchestrator(capture=UnexpectedCapture())

    result = asyncio.run(orchestrator.interact(_request(utterance=utterance, play_audio=False)))

    assert result.status is VoiceInteractionStatus.COMPLETED
    assert result.metrics.capture_seconds is None
    assert result.metrics.audio_seconds == PCM.duration_seconds
    assert core.inputs == ["hello"]


def test_orchestrator_recovers_after_synthesis_failure() -> None:
    synthesizer = FakeSynthesizer(fail=True)
    orchestrator, core, _ = _orchestrator(synthesizer=synthesizer)

    failed = asyncio.run(orchestrator.interact(_request()))
    synthesizer.fail = False
    recovered = asyncio.run(orchestrator.interact(_request()))

    assert failed.status is VoiceInteractionStatus.SYNTHESIS_FAILED
    assert recovered.status is VoiceInteractionStatus.COMPLETED
    assert core.inputs == ["hello", "hello"]


def test_concurrent_interaction_is_rejected_and_recovery_is_possible() -> None:
    capture = BlockingCapture()
    orchestrator, _, _ = _orchestrator(capture=capture)

    async def scenario() -> None:
        task = asyncio.create_task(orchestrator.interact(_request()))
        while not capture.started:
            await asyncio.sleep(0)
        with pytest.raises(VoiceInteractionBusyError):
            await orchestrator.interact(_request())
        capture.release.set()
        assert (await task).status is VoiceInteractionStatus.COMPLETED

    asyncio.run(scenario())


def test_external_cancellation_retains_ownership_until_blocking_capture_returns() -> None:
    capture = BlockingCapture()
    orchestrator, _, _ = _orchestrator(capture=capture)

    async def scenario() -> None:
        task = asyncio.create_task(orchestrator.interact(_request()))
        while not capture.started:
            await asyncio.sleep(0)
        task.cancel()
        await asyncio.sleep(0)
        assert not task.done()
        with pytest.raises(VoiceInteractionBusyError):
            await orchestrator.interact(_request())
        capture.release.set()
        assert (await task).status is VoiceInteractionStatus.CANCELLED
        assert orchestrator.state is VoiceInteractionState.IDLE

    asyncio.run(scenario())
