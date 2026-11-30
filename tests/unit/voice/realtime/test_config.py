import pytest

from kosmos.voice.exceptions import AudioConfigurationError
from kosmos.voice.orchestration import ActivationMode
from kosmos.voice.realtime import RealTimeVoiceSettings, load_realtime_voice_settings


def test_defaults_require_explicit_enablement_and_manual_activation() -> None:
    settings = load_realtime_voice_settings({})

    assert settings.enabled is False
    assert settings.activation_mode is ActivationMode.MANUAL
    assert settings.follow_up_enabled is False
    assert settings.acoustic_barge_in_enabled is False


def test_configuration_loads_bounded_session_policy() -> None:
    settings = load_realtime_voice_settings(
        {
            "KOSMOS_VOICE_REALTIME_ENABLED": "true",
            "KOSMOS_VOICE_REALTIME_ACTIVATION": "wake-word",
            "KOSMOS_VOICE_FOLLOW_UP_ENABLED": "true",
            "KOSMOS_VOICE_FOLLOW_UP_TIMEOUT_SECONDS": "7",
            "KOSMOS_VOICE_POST_PLAYBACK_RECOVERY_SECONDS": "0.5",
        }
    )

    assert settings.activation_mode is ActivationMode.WAKE_WORD
    assert settings.follow_up_enabled is True
    assert settings.follow_up_timeout_seconds == 7
    assert settings.post_playback_recovery_seconds == 0.5


@pytest.mark.parametrize(
    "values",
    [
        {"KOSMOS_VOICE_REALTIME_ACTIVATION": "automatic"},
        {"KOSMOS_VOICE_FOLLOW_UP_TIMEOUT_SECONDS": "0"},
        {"KOSMOS_VOICE_WAKE_WORD_HANDOFF_SECONDS": "3"},
    ],
)
def test_configuration_rejects_ambiguous_or_unbounded_values(values: dict[str, str]) -> None:
    with pytest.raises(AudioConfigurationError):
        load_realtime_voice_settings(values)


def test_settings_keep_speed_independent_from_real_time_policy() -> None:
    settings = RealTimeVoiceSettings(enabled=True)

    assert not hasattr(settings, "length_scale")
