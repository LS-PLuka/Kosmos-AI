"""Side-effect-free configuration for real-time voice interaction."""

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass

from kosmos.voice.exceptions import AudioConfigurationError
from kosmos.voice.orchestration import ActivationMode


@dataclass(frozen=True, slots=True)
class RealTimeVoiceSettings:
    enabled: bool = False
    activation_mode: ActivationMode = ActivationMode.MANUAL
    initial_speech_timeout_seconds: float = 10.0
    follow_up_enabled: bool = False
    follow_up_timeout_seconds: float = 5.0
    wake_word_handoff_seconds: float = 0.5
    post_playback_recovery_seconds: float = 0.25
    acoustic_barge_in_enabled: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.enabled, bool):
            raise AudioConfigurationError("Real-time voice enabled must be boolean")
        if not isinstance(self.activation_mode, ActivationMode):
            raise AudioConfigurationError("Real-time activation mode is invalid")
        _duration(self.initial_speech_timeout_seconds, "Initial speech timeout", 1.0, 60.0)
        _duration(self.follow_up_timeout_seconds, "Follow-up timeout", 1.0, 60.0)
        _duration(self.wake_word_handoff_seconds, "Wake-word handoff", 0.0, 2.0)
        _duration(self.post_playback_recovery_seconds, "Playback recovery", 0.0, 2.0)
        if not isinstance(self.follow_up_enabled, bool):
            raise AudioConfigurationError("Follow-up enabled must be boolean")
        if not isinstance(self.acoustic_barge_in_enabled, bool):
            raise AudioConfigurationError("Acoustic barge-in enabled must be boolean")


def load_realtime_voice_settings(
    environment: Mapping[str, str] | None = None,
) -> RealTimeVoiceSettings:
    values = dict(os.environ if environment is None else environment)
    activation = values.get("KOSMOS_VOICE_REALTIME_ACTIVATION", "manual").strip().lower()
    try:
        activation_mode = ActivationMode(activation.replace("-", "_"))
    except ValueError:
        raise AudioConfigurationError(
            "Real-time activation must be 'manual' or 'wake-word'"
        ) from None

    return RealTimeVoiceSettings(
        enabled=_boolean(values.get("KOSMOS_VOICE_REALTIME_ENABLED", "false"), "Real-time voice"),
        activation_mode=activation_mode,
        initial_speech_timeout_seconds=_number(
            values.get("KOSMOS_VOICE_INITIAL_SPEECH_TIMEOUT_SECONDS", "10"),
            "Initial speech timeout",
        ),
        follow_up_enabled=_boolean(
            values.get("KOSMOS_VOICE_FOLLOW_UP_ENABLED", "false"), "Follow-up"
        ),
        follow_up_timeout_seconds=_number(
            values.get("KOSMOS_VOICE_FOLLOW_UP_TIMEOUT_SECONDS", "5"), "Follow-up timeout"
        ),
        wake_word_handoff_seconds=_number(
            values.get("KOSMOS_VOICE_WAKE_WORD_HANDOFF_SECONDS", "0.5"),
            "Wake-word handoff",
        ),
        post_playback_recovery_seconds=_number(
            values.get("KOSMOS_VOICE_POST_PLAYBACK_RECOVERY_SECONDS", "0.25"),
            "Playback recovery",
        ),
        acoustic_barge_in_enabled=_boolean(
            values.get("KOSMOS_VOICE_ACOUSTIC_BARGE_IN_ENABLED", "false"),
            "Acoustic barge-in",
        ),
    )


def _boolean(value: str, name: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise AudioConfigurationError(f"{name} must be boolean")


def _number(value: str, name: str) -> float:
    try:
        return float(value)
    except ValueError:
        raise AudioConfigurationError(f"{name} must be numeric") from None


def _duration(value: object, name: str, minimum: float, maximum: float) -> None:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not minimum <= value <= maximum
    ):
        raise AudioConfigurationError(
            f"{name} must be finite and from {minimum:g} to {maximum:g} seconds"
        )
