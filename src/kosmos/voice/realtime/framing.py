"""Deterministic distribution from one capture stream to voice consumers."""

from dataclasses import dataclass

from kosmos.voice.audio import CapturedAudioChunk
from kosmos.voice.vad import AudioFramer, AudioWindow
from kosmos.voice.wakeword import WakeWordWindow
from kosmos.voice.wakeword.framing import WakeWordFramer


@dataclass(frozen=True, slots=True)
class DistributedAudioFrames:
    vad: tuple[AudioWindow, ...]
    wake_word: tuple[WakeWordWindow, ...]
    discontinuity: bool


class RealTimeAudioDistributor:
    """Fan one ordered PCM timeline into independently framed bounded windows."""

    def __init__(self) -> None:
        self._vad = AudioFramer()
        self._wake_word = WakeWordFramer()
        self._expected_capture_frame = 0
        self._discontinuity_count = 0

    @property
    def discontinuity_count(self) -> int:
        return self._discontinuity_count

    @property
    def pending_frames(self) -> int:
        return self._vad.pending_frames + self._wake_word.residual_frame_count

    @property
    def vad_pending_frames(self) -> int:
        return self._vad.pending_frames

    def push(self, captured: CapturedAudioChunk) -> DistributedAudioFrames:
        discontinuity = (
            captured.discontinuity or captured.start_frame != self._expected_capture_frame
        )
        if discontinuity:
            self._discontinuity_count += 1
            self._reset_framers()

        self._expected_capture_frame = captured.end_frame
        return DistributedAudioFrames(
            vad=self._vad.push(captured.audio),
            wake_word=self._wake_word.push(captured.audio),
            discontinuity=discontinuity,
        )

    def reset(self) -> None:
        self._reset_framers()
        self._expected_capture_frame = 0

    def discard(self, captured: CapturedAudioChunk) -> bool:
        """Advance the capture timeline without exposing gated audio to consumers."""

        discontinuity = (
            captured.discontinuity or captured.start_frame != self._expected_capture_frame
        )
        if discontinuity:
            self._discontinuity_count += 1
        self._reset_framers()
        self._expected_capture_frame = captured.end_frame
        return discontinuity

    def _reset_framers(self) -> None:
        self._vad.reset()
        self._wake_word.reset()
