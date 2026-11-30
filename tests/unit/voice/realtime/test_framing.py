from array import array

from kosmos.voice.audio import AudioChunk, AudioFormat, CapturedAudioChunk
from kosmos.voice.realtime import RealTimeAudioDistributor

FORMAT = AudioFormat(16_000, 1)


def _captured(values: range, start: int, *, discontinuity: bool = False) -> CapturedAudioChunk:
    return CapturedAudioChunk(
        AudioChunk(array("h", values).tobytes(), FORMAT),
        start,
        discontinuity,
    )


def test_distribution_preserves_independent_partial_windows_and_sample_order() -> None:
    distributor = RealTimeAudioDistributor()

    first = distributor.push(_captured(range(300), 0))
    second = distributor.push(_captured(range(300, 1_500), 300))

    assert first.vad == () and first.wake_word == ()
    assert len(second.vad) == 2
    assert len(second.wake_word) == 1
    assert array("h", second.vad[0].audio.data).tolist() == list(range(512))
    assert array("h", second.wake_word[0].audio.data).tolist() == list(range(1_280))
    assert distributor.pending_frames < 512 + 1_280


def test_discontinuity_resets_both_consumers_without_joining_audio() -> None:
    distributor = RealTimeAudioDistributor()
    distributor.push(_captured(range(300), 0))

    result = distributor.push(_captured(range(1_280), 300, discontinuity=True))

    assert result.discontinuity is True
    assert result.vad[0].start_frame == 0
    assert result.wake_word[0].start_frame == 0
    assert distributor.discontinuity_count == 1


def test_timeline_gap_is_an_explicit_discontinuity() -> None:
    distributor = RealTimeAudioDistributor()
    distributor.push(_captured(range(512), 0))

    result = distributor.push(_captured(range(512), 2_000))

    assert result.discontinuity is True
    assert distributor.discontinuity_count == 1


def test_gated_audio_advances_timeline_without_reaching_consumers() -> None:
    distributor = RealTimeAudioDistributor()
    distributor.discard(_captured(range(512), 0))

    result = distributor.push(_captured(range(512), 512))

    assert result.discontinuity is False
    assert len(result.vad) == 1
    assert array("h", result.vad[0].audio.data).tolist() == list(range(512))
