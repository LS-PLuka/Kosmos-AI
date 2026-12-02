"""Immutable models for one bounded voice interaction."""

from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID

from kosmos.core.orchestration import EffortLevel, OrchestrationResult
from kosmos.intelligence.tools import ToolAuthorization
from kosmos.voice.stt import SpeechRecognitionResult
from kosmos.voice.tts import SpeechSynthesisResult
from kosmos.voice.vad import Utterance, UtteranceEndReason
from kosmos.voice.wakeword.models import WakeWordDetection


class ActivationMode(StrEnum):
    MANUAL = "manual"
    WAKE_WORD = "wake_word"


class VoiceInteractionState(StrEnum):
    IDLE = "idle"
    CAPTURING = "capturing"
    DETECTING_SPEECH = "detecting_speech"
    TRANSCRIBING = "transcribing"
    THINKING = "thinking"
    SYNTHESIZING = "synthesizing"
    SPEAKING = "speaking"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"


class VoiceInteractionStatus(StrEnum):
    COMPLETED = "completed"
    NO_SPEECH = "no_speech"
    NO_TRANSCRIPTION = "no_transcription"
    ACTIVATION_UNAVAILABLE = "activation_unavailable"
    RECOGNITION_FAILED = "recognition_failed"
    CORE_FAILED = "core_failed"
    SYNTHESIS_FAILED = "synthesis_failed"
    PLAYBACK_FAILED = "playback_failed"
    CANCELLED = "cancelled"
    CONFIGURATION_FAILED = "configuration_failed"


@dataclass(frozen=True, slots=True)
class VoiceInteractionRequest:
    session_id: UUID
    model: str
    capture_duration_seconds: float
    activation_mode: ActivationMode = ActivationMode.MANUAL
    wake_word_detection: WakeWordDetection | None = None
    effort: EffortLevel = EffortLevel.LOW
    authorization: ToolAuthorization = field(default_factory=ToolAuthorization)
    selected_tools: tuple[str, ...] = ()
    synthesize: bool = True
    play_audio: bool = True
    utterance: Utterance | None = None


@dataclass(frozen=True, slots=True)
class VoiceInteractionMetrics:
    total_seconds: float
    capture_seconds: float | None = None
    audio_seconds: float | None = None
    vad_seconds: float | None = None
    recognition_seconds: float | None = None
    core_seconds: float | None = None
    synthesis_seconds: float | None = None
    playback_seconds: float | None = None
    captured_frames: int | None = None
    vad_utterance_count: int = 0
    vad_discarded_count: int = 0
    utterance_frames: int | None = None
    speech_frames: int | None = None
    pre_roll_frames: int | None = None
    post_roll_frames: int | None = None
    utterance_end_reason: UtteranceEndReason | None = None
    fixed_capture_boundary_reached: bool = False
    speech_reached_capture_boundary: bool = False
    insufficient_speech_confirmation: bool = False
    stt_segment_count: int | None = None
    stt_last_segment_end_seconds: float | None = None
    stt_trailing_speech_gap_seconds: float | None = None


@dataclass(frozen=True, slots=True)
class VoiceInteractionResult:
    status: VoiceInteractionStatus
    state: VoiceInteractionState
    metrics: VoiceInteractionMetrics
    transcript: str | None = None
    response: str | None = None
    recognition: SpeechRecognitionResult | None = None
    core: OrchestrationResult | None = None
    synthesis: SpeechSynthesisResult | None = None
    failure: str | None = None
