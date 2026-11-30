"""Voice benchmark contracts, scenario catalog, metrics, and reporting."""

from kosmos.benchmarking.voice.metrics import (
    AudioSignalMetrics,
    ErrorRateMetrics,
    WakeWordEvaluation,
    analyze_pcm,
    evaluate_transcription,
    evaluate_wake_word,
)
from kosmos.benchmarking.voice.models import (
    VoiceBenchmarkConfig,
    VoiceBenchmarkRun,
    VoiceExecutionMode,
    VoiceScenario,
    VoiceScenarioResult,
    VoiceSuite,
)
from kosmos.benchmarking.voice.scenarios import (
    VOICE_SCENARIO_VERSION,
    list_voice_scenarios,
    select_voice_scenarios,
)

__all__ = [
    "VOICE_SCENARIO_VERSION",
    "AudioSignalMetrics",
    "ErrorRateMetrics",
    "VoiceBenchmarkConfig",
    "VoiceBenchmarkRun",
    "VoiceExecutionMode",
    "VoiceScenario",
    "VoiceScenarioResult",
    "VoiceSuite",
    "WakeWordEvaluation",
    "analyze_pcm",
    "evaluate_transcription",
    "evaluate_wake_word",
    "list_voice_scenarios",
    "select_voice_scenarios",
]
