"""Public Text-to-Speech contracts, models, and configuration."""

from kosmos.voice.tts.config import TTSSettings, VoiceMetadata, load_tts_settings
from kosmos.voice.tts.models import (
    SpeechSynthesisMetrics,
    SpeechSynthesisRequest,
    SpeechSynthesisResult,
    SpeechSynthesisSettings,
    SpeechVoice,
)
from kosmos.voice.tts.output import apply_output_gain, mono_to_stereo
from kosmos.voice.tts.ports import SpeechSynthesizer
from kosmos.voice.tts.text import prepare_text, segment_text

__all__ = [
    "SpeechSynthesisMetrics",
    "SpeechSynthesisRequest",
    "SpeechSynthesisResult",
    "SpeechSynthesisSettings",
    "SpeechSynthesizer",
    "SpeechVoice",
    "TTSSettings",
    "VoiceMetadata",
    "apply_output_gain",
    "load_tts_settings",
    "mono_to_stereo",
    "prepare_text",
    "segment_text",
]
