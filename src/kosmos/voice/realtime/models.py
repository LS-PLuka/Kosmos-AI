"""Immutable models for explicitly enabled real-time voice sessions."""

from dataclasses import dataclass
from enum import StrEnum

from kosmos.voice.orchestration import VoiceInteractionResult


class RealTimeSessionState(StrEnum):
    DISABLED = "disabled"
    WAITING_FOR_ACTIVATION = "waiting_for_activation"
    LISTENING = "listening"
    CAPTURING_SPEECH = "capturing_speech"
    PROCESSING = "processing"
    FOLLOW_UP = "follow_up"
    INTERRUPTING = "interrupting"
    CANCELLED = "cancelled"
    ERROR = "error"
    CLOSED = "closed"


@dataclass(frozen=True, slots=True)
class RealTimeSessionMetrics:
    capture_seconds: float
    captured_frames: int
    capture_blocks: int
    queue_high_water_mark: int
    discontinuity_count: int
    interaction_count: int
    recovery_discarded_frames: int
    insufficient_speech_count: int
    vad_residual_frames: int


@dataclass(frozen=True, slots=True)
class RealTimeSessionResult:
    state: RealTimeSessionState
    interactions: tuple[VoiceInteractionResult, ...]
    metrics: RealTimeSessionMetrics
    failure: str | None = None
