"""Immutable voice benchmark definitions and evidence records."""

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from types import MappingProxyType

from kosmos.benchmarking.models import BenchmarkStatus

_IDENTIFIER = re.compile(r"[a-z][a-z0-9_]{0,63}\Z")
MetricValue = bool | int | float | str | None


class VoiceExecutionMode(StrEnum):
    """Evidence provenance for every voice result."""

    SIMULATED = "SIMULATED"
    LIVE_COMPONENT = "LIVE_COMPONENT"
    LIVE_INTERACTION = "LIVE_INTERACTION"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class VoiceSuite(StrEnum):
    """Bounded groups in the versioned voice scenario catalog."""

    QUICK = "quick"
    COMPONENTS = "components"
    INTEGRATION = "integration"
    REALTIME = "realtime"
    PERFORMANCE = "performance"
    VOICE_QUALITY = "voice_quality"
    CALIBRATION = "calibration"
    OFFLINE = "offline"


class VoiceCategory(StrEnum):
    AUDIO = "audio"
    TTS = "tts"
    STT = "stt"
    VAD = "vad"
    WAKE_WORD = "wake_word"
    ORCHESTRATION = "orchestration"
    REALTIME = "realtime"
    PERFORMANCE = "performance"
    PRIVACY = "privacy"
    VOICE_QUALITY = "voice_quality"


@dataclass(frozen=True, slots=True)
class VoiceScenario:
    """One selected voice behavior with explicit evidence requirements."""

    identifier: str
    category: VoiceCategory
    description: str
    suites: tuple[VoiceSuite, ...]
    supported_modes: tuple[VoiceExecutionMode, ...]
    manual_review: bool = False
    required_evidence: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _validate_identifier(self.identifier, "scenario identifier")
        if not isinstance(self.category, VoiceCategory):
            raise TypeError("category must be a VoiceCategory")
        if not isinstance(self.description, str) or not self.description.strip():
            raise ValueError("description must be non-empty text")
        suites = _typed_unique(self.suites, VoiceSuite, "suites")
        modes = _typed_unique(self.supported_modes, VoiceExecutionMode, "supported modes")
        if not suites or not modes:
            raise ValueError("scenario suites and supported modes must not be empty")
        evidence = tuple(self.required_evidence)
        if not all(isinstance(item, str) and item.strip() for item in evidence):
            raise ValueError("required evidence must contain non-empty text")
        if not isinstance(self.manual_review, bool):
            raise TypeError("manual_review must be boolean")
        if self.manual_review and VoiceExecutionMode.MANUAL_REVIEW not in modes:
            raise ValueError("manual-review scenarios must support MANUAL_REVIEW")
        object.__setattr__(self, "suites", suites)
        object.__setattr__(self, "supported_modes", modes)
        object.__setattr__(self, "required_evidence", evidence)


@dataclass(frozen=True, slots=True)
class VoiceBenchmarkConfig:
    """Validated sampling and scenario selection for one bounded run."""

    suite: VoiceSuite
    execution_mode: VoiceExecutionMode
    scenario_ids: tuple[str, ...] = ()
    repetitions: int = 1
    warmup_runs: int = 0
    hardware_authorized: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.suite, VoiceSuite):
            raise TypeError("suite must be a VoiceSuite")
        if not isinstance(self.execution_mode, VoiceExecutionMode):
            raise TypeError("execution_mode must be a VoiceExecutionMode")
        identifiers = tuple(self.scenario_ids)
        for identifier in identifiers:
            _validate_identifier(identifier, "scenario identifier")
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("scenario identifiers must be unique")
        _validate_count(self.repetitions, "repetitions", 1)
        _validate_count(self.warmup_runs, "warmup_runs", 0)
        if not isinstance(self.hardware_authorized, bool):
            raise TypeError("hardware_authorized must be boolean")
        if (
            self.execution_mode is VoiceExecutionMode.LIVE_INTERACTION
            and not self.hardware_authorized
        ):
            raise ValueError("live interaction requires explicit hardware authorization")
        object.__setattr__(self, "scenario_ids", identifiers)


@dataclass(frozen=True, slots=True)
class VoiceObservation:
    """Privacy-safe evidence returned by one scenario executor."""

    status: BenchmarkStatus
    reason: str
    metrics: Mapping[str, MetricValue] = field(default_factory=dict)
    checks: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.status, BenchmarkStatus):
            raise TypeError("status must be a BenchmarkStatus")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ValueError("reason must be non-empty text")
        metrics = dict(self.metrics)
        for name, value in metrics.items():
            _validate_identifier(name, "metric name")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("floating-point metrics must be finite")
            if not isinstance(value, bool | int | float | str | type(None)):
                raise TypeError("metric values must be scalar and privacy-safe")
        object.__setattr__(self, "metrics", MappingProxyType(metrics))
        object.__setattr__(self, "checks", _text_tuple(self.checks, "checks"))
        object.__setattr__(self, "limitations", _text_tuple(self.limitations, "limitations"))


@dataclass(frozen=True, slots=True)
class VoiceScenarioResult:
    scenario_id: str
    category: VoiceCategory
    repetition: int
    warmup: bool
    execution_mode: VoiceExecutionMode
    status: BenchmarkStatus
    reason: str
    metrics: Mapping[str, MetricValue] = field(default_factory=dict)
    checks: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class VoiceBenchmarkMetadata:
    kosmos_version: str
    python_version: str
    operating_system: str
    started_at: datetime
    scenario_version: str
    component_versions: Mapping[str, str] = field(default_factory=dict)
    configuration: Mapping[str, MetricValue] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "component_versions", MappingProxyType(dict(self.component_versions))
        )
        object.__setattr__(self, "configuration", MappingProxyType(dict(self.configuration)))


@dataclass(frozen=True, slots=True)
class VoiceBenchmarkRun:
    config: VoiceBenchmarkConfig
    metadata: VoiceBenchmarkMetadata
    results: tuple[VoiceScenarioResult, ...]


def _validate_identifier(value: object, name: str) -> None:
    if not isinstance(value, str) or _IDENTIFIER.fullmatch(value) is None:
        raise ValueError(f"{name} must be a snake_case identifier")


def _typed_unique(values: Sequence[object], expected: type, name: str) -> tuple:
    if isinstance(values, str | bytes) or not isinstance(values, Sequence):
        raise TypeError(f"{name} must be a sequence")
    result = tuple(values)
    if not all(isinstance(item, expected) for item in result):
        raise TypeError(f"{name} contains an invalid value")
    if len(result) != len(set(result)):
        raise ValueError(f"{name} must be unique")
    return result


def _text_tuple(values: Sequence[str], name: str) -> tuple[str, ...]:
    result = tuple(values)
    if not all(isinstance(item, str) and item.strip() for item in result):
        raise ValueError(f"{name} must contain non-empty text")
    return result


def _validate_count(value: object, name: str, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")
