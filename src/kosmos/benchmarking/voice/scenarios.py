"""Versioned Stage 02.8 voice benchmark scenario catalog."""

from kosmos.benchmarking.voice.models import (
    VoiceCategory,
    VoiceExecutionMode,
    VoiceScenario,
    VoiceSuite,
)

VOICE_SCENARIO_VERSION = "1.1"
_SIMULATED_AND_LIVE = (
    VoiceExecutionMode.SIMULATED,
    VoiceExecutionMode.LIVE_COMPONENT,
)
_INTEGRATED = (
    VoiceExecutionMode.SIMULATED,
    VoiceExecutionMode.LIVE_INTERACTION,
)
_MANUAL = (VoiceExecutionMode.MANUAL_REVIEW,)

_SCENARIOS = (
    VoiceScenario(
        "audio_pcm_integrity",
        VoiceCategory.AUDIO,
        "Validate PCM framing, duration, amplitude, silence, and clipping evidence.",
        (VoiceSuite.QUICK, VoiceSuite.COMPONENTS),
        _SIMULATED_AND_LIVE,
        required_evidence=("PCM format", "frame count", "amplitude analysis"),
    ),
    VoiceScenario(
        "audio_channel_policy",
        VoiceCategory.AUDIO,
        "Validate neutral gain, exactly-once attenuation, and mono-to-stereo duplication.",
        (VoiceSuite.COMPONENTS,),
        _SIMULATED_AND_LIVE,
        required_evidence=("input PCM", "output PCM", "configured gain"),
    ),
    VoiceScenario(
        "tts_synthesis",
        VoiceCategory.TTS,
        "Measure synthesis success, latency, duration, RTF, and PCM validity.",
        (VoiceSuite.QUICK, VoiceSuite.COMPONENTS, VoiceSuite.PERFORMANCE),
        _SIMULATED_AND_LIVE,
        required_evidence=("local model identity", "synthesis metrics"),
    ),
    VoiceScenario(
        "tts_cadence_comparison",
        VoiceCategory.TTS,
        "Compare Piper length scales 1.00, 1.05, 1.10, 1.15, and 1.25 under equal text.",
        (VoiceSuite.PERFORMANCE, VoiceSuite.VOICE_QUALITY),
        (VoiceExecutionMode.LIVE_COMPONENT, VoiceExecutionMode.MANUAL_REVIEW),
        manual_review=True,
        required_evidence=("equal corpus", "audio durations", "maintainer scorecards"),
    ),
    VoiceScenario(
        "voice_quality_scorecard",
        VoiceCategory.VOICE_QUALITY,
        "Collect maintainer listening scores without inferring subjective approval.",
        (VoiceSuite.VOICE_QUALITY,),
        _MANUAL,
        manual_review=True,
        required_evidence=("candidate identity", "completed scorecard"),
    ),
    VoiceScenario(
        "stt_reference_corpus",
        VoiceCategory.STT,
        "Measure raw and normalized WER/CER against consented reference audio.",
        (VoiceSuite.QUICK, VoiceSuite.COMPONENTS, VoiceSuite.PERFORMANCE),
        _SIMULATED_AND_LIVE,
        required_evidence=("reference transcript", "recognized transcript", "model revision"),
    ),
    VoiceScenario(
        "stt_base_small_comparison",
        VoiceCategory.STT,
        "Compare Faster Whisper Base and Small under equivalent CPU INT8 settings.",
        (VoiceSuite.PERFORMANCE,),
        (VoiceExecutionMode.LIVE_COMPONENT,),
        required_evidence=("equivalent corpus", "model revisions", "latency and error rates"),
    ),
    VoiceScenario(
        "vad_boundaries",
        VoiceCategory.VAD,
        "Measure onset, endpoint, clipping, misses, false speech, and discontinuities.",
        (VoiceSuite.COMPONENTS, VoiceSuite.CALIBRATION),
        _SIMULATED_AND_LIVE,
        required_evidence=("reference boundaries", "detected boundaries"),
    ),
    VoiceScenario(
        "vad_threshold_calibration",
        VoiceCategory.VAD,
        "Compare threshold and timing settings on the same labeled corpus.",
        (VoiceSuite.CALIBRATION,),
        (VoiceExecutionMode.LIVE_COMPONENT,),
        required_evidence=("labeled corpus", "complete calibration configuration"),
    ),
    VoiceScenario(
        "wake_word_classifier",
        VoiceCategory.WAKE_WORD,
        "Measure activation outcomes, latency, denominators, and observation duration.",
        (VoiceSuite.COMPONENTS, VoiceSuite.CALIBRATION),
        _SIMULATED_AND_LIVE,
        required_evidence=("classifier revision", "labeled split", "observation duration"),
    ),
    VoiceScenario(
        "wake_word_activation_policy",
        VoiceCategory.WAKE_WORD,
        "Validate confirmation, cooldown, rearm, reset, and repeated detections.",
        (VoiceSuite.QUICK, VoiceSuite.CALIBRATION),
        _SIMULATED_AND_LIVE,
        required_evidence=("ordered scores", "policy configuration"),
    ),
    VoiceScenario(
        "bounded_voice_pipeline",
        VoiceCategory.ORCHESTRATION,
        "Validate Activation to Playback success and bounded failure semantics.",
        (VoiceSuite.QUICK, VoiceSuite.INTEGRATION),
        _INTEGRATED,
        required_evidence=("interaction result", "stage timings", "terminal state"),
    ),
    VoiceScenario(
        "conversation_continuity",
        VoiceCategory.ORCHESTRATION,
        "Validate shared conversation context across independent voice interactions.",
        (VoiceSuite.INTEGRATION, VoiceSuite.REALTIME),
        _INTEGRATED,
        required_evidence=("multiple interaction results", "shared session identity"),
    ),
    VoiceScenario(
        "realtime_lifecycle",
        VoiceCategory.REALTIME,
        "Validate startup, endpoint, follow-up, cancellation, cleanup, and recovery.",
        (VoiceSuite.REALTIME,),
        _INTEGRATED,
        required_evidence=("session metrics", "terminal state", "resource cleanup"),
    ),
    VoiceScenario(
        "manual_interruption",
        VoiceCategory.REALTIME,
        "Validate accessible manual cancellation and recovery; acoustic barge-in is excluded.",
        (VoiceSuite.REALTIME,),
        _INTEGRATED,
        required_evidence=("cancellation transition", "subsequent successful interaction"),
    ),
    VoiceScenario(
        "self_transcription_prevention",
        VoiceCategory.PRIVACY,
        "Validate capture gating, processor reset, and stale-audio discard.",
        (VoiceSuite.INTEGRATION, VoiceSuite.REALTIME),
        _INTEGRATED,
        required_evidence=("capture state timeline", "processor resets"),
    ),
    VoiceScenario(
        "end_to_end_latency",
        VoiceCategory.PERFORMANCE,
        "Measure monotonic lifecycle timings without equating playback start to audible sound.",
        (VoiceSuite.PERFORMANCE,),
        (VoiceExecutionMode.LIVE_INTERACTION,),
        required_evidence=("monotonic stage timestamps", "endpoint reference definition"),
    ),
    VoiceScenario(
        "resource_contention",
        VoiceCategory.PERFORMANCE,
        "Observe voice and Ollama resource use during representative integrated interactions.",
        (VoiceSuite.PERFORMANCE,),
        (VoiceExecutionMode.LIVE_INTERACTION,),
        required_evidence=("sampling source", "sampling interval", "raw measurements"),
    ),
    VoiceScenario(
        "offline_operation",
        VoiceCategory.PRIVACY,
        "Verify local artifacts, disabled cloud behavior, and no automatic fallback.",
        (VoiceSuite.OFFLINE,),
        (VoiceExecutionMode.LIVE_INTERACTION, VoiceExecutionMode.MANUAL_REVIEW),
        manual_review=True,
        required_evidence=("maintainer-controlled isolation", "local component results"),
    ),
)


def list_voice_scenarios() -> tuple[VoiceScenario, ...]:
    return _SCENARIOS


def select_voice_scenarios(
    suite: VoiceSuite, identifiers: tuple[str, ...] = ()
) -> tuple[VoiceScenario, ...]:
    selected = tuple(scenario for scenario in _SCENARIOS if suite in scenario.suites)
    if not identifiers:
        return selected
    available = {scenario.identifier: scenario for scenario in selected}
    unknown = tuple(identifier for identifier in identifiers if identifier not in available)
    if unknown:
        raise ValueError(f"scenarios are not in suite {suite.value}: {', '.join(unknown)}")
    return tuple(available[identifier] for identifier in identifiers)
