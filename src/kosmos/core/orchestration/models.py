"""Public immutable results and operational metrics for core orchestration."""

from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID, uuid4

from kosmos.core.orchestration.effort import EffortLevel, EffortStrategy
from kosmos.intelligence.context import (
    ContextCategoryMetrics,
    ContextProfile,
    TokenCountMethod,
)
from kosmos.intelligence.conversation import ContextSelectionMetrics
from kosmos.intelligence.models import InferenceMetrics
from kosmos.intelligence.routing import RoutingEvidence
from kosmos.intelligence.tools.models import ToolCall, ToolResult


@dataclass(frozen=True, slots=True)
class ToolSelectionEvidence:
    """Content-free evidence for deterministic narrowing before provider exposure."""

    registered: tuple[str, ...] = ()
    domain_relevant: tuple[str, ...] = ()
    explicitly_selected: tuple[str, ...] = ()
    authorized: tuple[str, ...] = ()
    route_relevant: tuple[str, ...] = ()
    effective: tuple[str, ...] = ()


class OrchestrationStatus(str, Enum):
    """Stable terminal states that are safe for application-level handling."""

    COMPLETED = "completed"
    INFERENCE_LIMIT = "inference_limit"
    TOOL_LIMIT = "tool_limit"
    TOOL_CORRECTION_LIMIT = "tool_correction_limit"
    REPEATED_TOOL_CALL = "repeated_tool_call"
    CONTEXT_LIMIT = "context_limit"
    TIMEOUT = "timeout"
    PROVIDER_TIMEOUT = "provider_timeout"
    PROVIDER_HTTP_ERROR = "provider_http_error"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    INVALID_RESPONSE = "invalid_response"
    INFERENCE_ERROR = "inference_error"
    AUTHORIZATION_DENIED = "authorization_denied"
    PARTIAL_RESULT = "partial_result"
    UNCERTAIN_EXECUTION = "uncertain_execution"


class FailureClass(str, Enum):
    """Operational classification used for bounded recovery decisions."""

    NONE = "none"
    RECOVERABLE = "recoverable"
    TERMINAL = "terminal"
    AUTHORIZATION = "authorization"
    CANCELLATION = "cancellation"
    UNCERTAIN_EXECUTION = "uncertain_execution"


class TraceOutcome(str, Enum):
    """Privacy-safe outcome of one attempted operational step."""

    ATTEMPTED = "attempted"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True, slots=True)
class ExecutionTraceEvent:
    """One content-free event in a turn trace."""

    stage: str
    operation: str
    outcome: TraceOutcome
    duration_seconds: float
    tool_name: str | None = None
    tool_status: str | None = None
    failure_class: FailureClass = FailureClass.NONE

    def __post_init__(self) -> None:
        if not self.stage or not self.operation:
            raise ValueError("trace stage and operation must be non-empty")
        if self.duration_seconds < 0:
            raise ValueError("trace duration must not be negative")
        if self.tool_name is not None and not self.tool_name:
            raise ValueError("trace tool name must be non-empty")


@dataclass(frozen=True, slots=True)
class ExecutionTrace:
    """Bounded, privacy-safe correlation and failure evidence for one turn."""

    session_id: UUID
    turn_id: UUID = field(default_factory=uuid4)
    stop_reason: OrchestrationStatus | None = None
    failure_class: FailureClass = FailureClass.NONE
    events: tuple[ExecutionTraceEvent, ...] = ()

    def __post_init__(self) -> None:
        events = tuple(self.events)
        if not all(isinstance(event, ExecutionTraceEvent) for event in events):
            raise TypeError("trace events must contain ExecutionTraceEvent values")
        object.__setattr__(self, "events", events)


def classify_failure(status: OrchestrationStatus) -> FailureClass:
    """Return the recovery class for a terminal orchestration status."""

    if status is OrchestrationStatus.COMPLETED:
        return FailureClass.NONE
    if status in {
        OrchestrationStatus.INVALID_RESPONSE,
        OrchestrationStatus.TOOL_CORRECTION_LIMIT,
    }:
        return FailureClass.RECOVERABLE
    if status is OrchestrationStatus.AUTHORIZATION_DENIED:
        return FailureClass.AUTHORIZATION
    if status is OrchestrationStatus.UNCERTAIN_EXECUTION:
        return FailureClass.UNCERTAIN_EXECUTION
    return FailureClass.TERMINAL


@dataclass(frozen=True, slots=True)
class ContextRequestMetrics:
    """Integrated serialized-budget measurements for one provider request."""

    request_kind: str
    character_budget: int
    serialized_request_characters: int
    selected_message_characters: int
    response_reserve_characters: int
    omitted_history_turns: int
    context_limit_reached: bool
    token_budget: int | None = None
    estimated_input_tokens: int | None = None
    response_reserve_tokens: int = 0
    token_count_method: TokenCountMethod = TokenCountMethod.CONSERVATIVE_ESTIMATE_V1
    token_count_exact: bool = False
    estimation_limitation: str | None = None
    profile: ContextProfile = ContextProfile.CONVERSATIONAL
    categories: tuple[ContextCategoryMetrics, ...] = ()
    character_budget_utilization: float = 0.0
    estimated_token_budget_utilization: float = 0.0
    provider_reported_input_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class ContextMetrics:
    """Measurements from conversation selection and subsequent provider requests."""

    conversation: ContextSelectionMetrics | None = None
    requests: tuple[ContextRequestMetrics, ...] = ()


@dataclass(frozen=True, slots=True)
class OrchestrationMetrics:
    """Measured coordination counts without inventing unavailable provider values."""

    elapsed_seconds: float
    inferences_started: int
    inferences_completed: int
    tool_proposals: int
    handlers_invoked: int
    tools_succeeded: int
    tools_rejected_or_failed: int
    effort: EffortLevel
    thinking: bool
    tool_corrections_attempted: int = 0
    repeated_tool_calls_suppressed: int = 0
    inference_metrics: tuple[InferenceMetrics, ...] = ()
    context: ContextMetrics = ContextMetrics()
    inference_metric_indices: tuple[int, ...] = ()
    routing: RoutingEvidence | None = None
    tool_selection: ToolSelectionEvidence = ToolSelectionEvidence()
    strategy: EffortStrategy | None = None
    trace: ExecutionTrace | None = None


@dataclass(frozen=True, slots=True)
class OrchestrationResult:
    """One completed or controlled terminal orchestration outcome."""

    session_id: UUID
    model: str
    effort: EffortLevel
    status: OrchestrationStatus
    content: str | None
    tool_results: tuple[ToolResult, ...]
    metrics: OrchestrationMetrics
    failure: str | None = None
    tool_calls: tuple[ToolCall, ...] = ()
