"""Central coordination of conversation, inference, tools, limits, and metrics."""

import asyncio
import json
import time
from collections.abc import AsyncIterator, Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import cast
from uuid import UUID, uuid4

from kosmos.core.exceptions import (
    ContextLimitExceededError,
    InferenceError,
    InvalidProviderResponseError,
    ProviderHTTPError,
    ProviderTimeoutError,
    ProviderUnavailableError,
    ToolCapabilityUnavailableError,
)
from kosmos.core.orchestration.context import OrchestrationContextPolicy
from kosmos.core.orchestration.effort import (
    EffortLevel,
    EffortPolicy,
    EffortStrategy,
    build_effort_strategy,
    default_effort_policies,
    resolve_effort_policy,
)
from kosmos.core.orchestration.guidance import build_tool_guidance
from kosmos.core.orchestration.models import (
    ContextMetrics,
    ContextRequestMetrics,
    ExecutionTrace,
    ExecutionTraceEvent,
    FailureClass,
    OrchestrationMetrics,
    OrchestrationResult,
    OrchestrationStatus,
    ToolSelectionEvidence,
    TraceOutcome,
    classify_failure,
)
from kosmos.intelligence.context import ContextProfile
from kosmos.intelligence.conversation import (
    ContextPolicy,
    ContextSelectionMetrics,
    ConversationEngine,
    ConversationSession,
    ConversationStream,
)
from kosmos.intelligence.models import (
    InferenceChunk,
    InferenceMetrics,
    InferenceRequest,
    InferenceResponse,
    Message,
    MessageRole,
)
from kosmos.intelligence.personality import KOSMOS_INSTITUTIONAL_KNOWLEDGE, PersonalityEngine
from kosmos.intelligence.providers.base import LLMProvider, ToolCallingProvider
from kosmos.intelligence.routing import IntentKind, IntentRouter, RoutingResult, RoutingStatus
from kosmos.intelligence.tools import (
    ToolAuthorization,
    ToolCall,
    ToolDefinition,
    ToolDomain,
    ToolExecutor,
    ToolInferenceRequest,
    ToolInferenceResponse,
    ToolMessage,
    ToolMessageRole,
    ToolRegistry,
    ToolResult,
    ToolResultStatus,
)
from kosmos.intelligence.tools.models import thaw_json


@dataclass(slots=True)
class _MetricsState:
    turn_id: UUID = field(default_factory=uuid4)
    inferences_started: int = 0
    inferences_completed: int = 0
    tool_proposals: int = 0
    handlers_invoked: int = 0
    tools_succeeded: int = 0
    tools_rejected_or_failed: int = 0
    tool_corrections_attempted: int = 0
    repeated_tool_calls_suppressed: int = 0
    inference_metrics: list[InferenceMetrics] = field(default_factory=list)
    inference_metric_indices: list[int] = field(default_factory=list)
    tool_results: list[ToolResult] = field(default_factory=list)
    tool_calls: list[ToolCall] = field(default_factory=list)
    conversation_context: ContextSelectionMetrics | None = None
    context_requests: list[ContextRequestMetrics] = field(default_factory=list)
    routing: RoutingResult | None = None
    tool_selection: ToolSelectionEvidence = field(default_factory=ToolSelectionEvidence)
    strategy: EffortStrategy | None = None
    trace_events: list[ExecutionTraceEvent] = field(default_factory=list)


class _TurnStopped(Exception):
    def __init__(self, status: OrchestrationStatus, failure: str) -> None:
        super().__init__(failure)
        self.status = status
        self.failure = failure


class OrchestrationStream(AsyncIterator[InferenceChunk]):
    """Deadline-aware wrapper around a real conversation provider stream."""

    def __init__(
        self,
        upstream: ConversationStream,
        deadline_seconds: float,
        session_id: UUID,
        turn_id: UUID,
        context_metrics: ContextMetrics | None = None,
    ) -> None:
        self._upstream = upstream
        self._deadline = time.monotonic() + deadline_seconds
        self._context_metrics = context_metrics or ContextMetrics()
        self._session_id = session_id
        self._turn_id = turn_id
        self._started_at: float | None = None
        self._trace: ExecutionTrace | None = None

    def __aiter__(self) -> "OrchestrationStream":
        return self

    @property
    def context_metrics(self) -> ContextMetrics:
        """Return immutable context measurements available before stream consumption."""

        return self._context_metrics

    @property
    def trace(self) -> ExecutionTrace | None:
        """Return privacy-safe trace evidence once streaming terminates."""

        return self._trace

    async def __anext__(self) -> InferenceChunk:
        if self._started_at is None:
            self._started_at = time.monotonic()
        remaining = self._deadline - time.monotonic()

        if remaining <= 0:
            await self._finish(OrchestrationStatus.TIMEOUT, TraceOutcome.FAILED)
            raise TimeoutError("orchestration streaming deadline exceeded")

        try:
            chunk = await asyncio.wait_for(anext(self._upstream), timeout=remaining)
            if chunk.done:
                self._finish_trace(OrchestrationStatus.COMPLETED, TraceOutcome.COMPLETED)
            return chunk
        except TimeoutError:
            await self._finish(OrchestrationStatus.TIMEOUT, TraceOutcome.FAILED)
            raise
        except asyncio.CancelledError:
            await self._finish(
                OrchestrationStatus.PARTIAL_RESULT,
                TraceOutcome.FAILED,
                FailureClass.CANCELLATION,
            )
            raise
        except StopAsyncIteration:
            await self._finish(OrchestrationStatus.PARTIAL_RESULT, TraceOutcome.FAILED)
            raise
        except ProviderTimeoutError:
            await self._finish(OrchestrationStatus.PROVIDER_TIMEOUT, TraceOutcome.FAILED)
            raise
        except ProviderHTTPError:
            await self._finish(OrchestrationStatus.PROVIDER_HTTP_ERROR, TraceOutcome.FAILED)
            raise
        except ProviderUnavailableError:
            await self._finish(OrchestrationStatus.PROVIDER_UNAVAILABLE, TraceOutcome.FAILED)
            raise
        except InvalidProviderResponseError:
            await self._finish(OrchestrationStatus.INVALID_RESPONSE, TraceOutcome.FAILED)
            raise
        except Exception:
            await self._finish(OrchestrationStatus.INFERENCE_ERROR, TraceOutcome.FAILED)
            raise

    async def aclose(self) -> None:
        """Close the underlying stream and release its reserved conversation turn."""
        if self._trace is None:
            await self._finish(OrchestrationStatus.PARTIAL_RESULT, TraceOutcome.SKIPPED)
        else:
            await self._upstream.aclose()

    async def _finish(
        self,
        status: OrchestrationStatus,
        outcome: TraceOutcome,
        failure_class: FailureClass | None = None,
    ) -> None:
        if self._trace is not None:
            return
        try:
            await self._upstream.aclose()
        finally:
            self._finish_trace(status, outcome, failure_class)

    def _finish_trace(
        self,
        status: OrchestrationStatus,
        outcome: TraceOutcome,
        failure_class: FailureClass | None = None,
    ) -> None:
        if self._trace is not None:
            return
        started = self._started_at if self._started_at is not None else time.monotonic()
        self._trace = ExecutionTrace(
            self._session_id,
            self._turn_id,
            status,
            failure_class or classify_failure(status),
            (
                ExecutionTraceEvent(
                    "inference",
                    "text_streaming",
                    outcome,
                    max(0.0, time.monotonic() - started),
                    failure_class=failure_class or classify_failure(status),
                ),
            ),
        )


class CoreOrchestrator:
    """Expose one provider-independent intelligence workflow for future interfaces."""

    def __init__(
        self,
        provider: LLMProvider,
        *,
        tool_registry: ToolRegistry | None = None,
        personality: PersonalityEngine | None = None,
        context_policy: ContextPolicy | None = None,
        orchestration_context_policy: OrchestrationContextPolicy | None = None,
        effort_policies: Mapping[EffortLevel, EffortPolicy] | None = None,
        default_effort: EffortLevel = EffortLevel.LOW,
        tool_provider: ToolCallingProvider | None = None,
        intent_router: IntentRouter | None = None,
    ) -> None:
        if not isinstance(default_effort, EffortLevel):
            raise TypeError("default_effort must be an EffortLevel")

        self._provider = provider
        self._registry = tool_registry or ToolRegistry()
        self._personality = personality or PersonalityEngine()
        self._conversation = ConversationEngine(provider, context_policy)
        self._context = orchestration_context_policy or OrchestrationContextPolicy()
        self._policies = self._validate_policies(effort_policies or default_effort_policies())
        self._default_effort = default_effort
        self._tool_provider = tool_provider or self._detect_tool_provider(provider)
        self._intent_router = intent_router

        resolve_effort_policy(default_effort, self._policies)

    def create_session(
        self,
        *,
        profile: ContextProfile = ContextProfile.CONVERSATIONAL,
        task_instruction: str | None = None,
    ) -> ConversationSession:
        """Create a session with deterministic behavioral and institutional instructions."""

        if not isinstance(profile, ContextProfile):
            raise TypeError("profile must be a ContextProfile")
        if profile is ContextProfile.SPECIALIZED_INTERNAL:
            if not isinstance(task_instruction, str) or not task_instruction.strip():
                raise ValueError("specialized internal sessions require a task instruction")
            instruction = task_instruction.strip()
        else:
            if task_instruction is not None:
                raise ValueError("task_instruction is only valid for specialized internal sessions")
            personality = self._personality.build_system_instruction()
            knowledge = KOSMOS_INSTITUTIONAL_KNOWLEDGE.build_instruction()
            instruction = "\n".join((personality, knowledge))
        return self._conversation.create_session(
            system_instruction=instruction,
            context_profile=profile,
        )

    def get_session(self, session_id: UUID) -> ConversationSession:
        """Return a read-only snapshot from the conversation source of truth."""

        return self._conversation.get_session(session_id)

    def clear_session(self, session_id: UUID) -> ConversationSession:
        """Clear an idle session through the conversation boundary."""

        return self._conversation.clear_session(session_id)

    def delete_session(self, session_id: UUID) -> None:
        """Delete an idle session through the conversation boundary."""

        self._conversation.delete_session(session_id)

    async def generate(
        self,
        session_id: UUID,
        content: str,
        *,
        model: str,
        effort: EffortLevel | None = None,
        authorization: ToolAuthorization | None = None,
        selected_tools: Iterable[str] = (),
        discovery_domains: Iterable[ToolDomain] = (),
        route_intent: bool = False,
    ) -> OrchestrationResult:
        """Coordinate one bounded turn and return measured structured evidence."""

        level = self._default_effort if effort is None else effort
        policy = resolve_effort_policy(level, self._policies)
        selected_tools = tuple(selected_tools)
        started_at = time.monotonic()
        state = _MetricsState()
        profile = self._conversation.get_session(session_id).context_profile
        active_authorization = authorization or ToolAuthorization()

        if not isinstance(route_intent, bool):
            raise TypeError("route_intent must be a boolean")
        if route_intent and self._intent_router is None:
            raise ValueError("route_intent requires an explicitly configured intent router")

        def record_context_selection(metrics: ContextSelectionMetrics) -> None:
            state.conversation_context = metrics

        try:
            async with asyncio.timeout(policy.deadline_seconds):
                tools_requested = bool(selected_tools)
                state.strategy = build_effort_strategy(
                    policy,
                    context_max_characters=self._context.max_context_characters,
                    context_response_reserve_characters=self._context.response_reserve_characters,
                    context_max_tokens=self._context.max_context_tokens,
                    context_response_reserve_tokens=self._context.response_reserve_tokens,
                    routing_requested=route_intent,
                    tools_requested=tools_requested,
                )
                routing = None
                if route_intent:
                    remaining_inferences = policy.max_inferences - state.inferences_started
                    if remaining_inferences < 1:
                        raise _TurnStopped(
                            OrchestrationStatus.INFERENCE_LIMIT,
                            "the shared inference budget was exhausted before routing",
                        )
                    routing_started = time.monotonic()
                    try:
                        routing = await cast(IntentRouter, self._intent_router).route(
                            content,
                            model=model,
                            allow_inference=True,
                            max_inferences=remaining_inferences,
                        )
                    except asyncio.CancelledError:
                        self._record_trace(
                            state,
                            "routing",
                            "intent",
                            TraceOutcome.UNCERTAIN,
                            time.monotonic() - routing_started,
                            failure_class=FailureClass.CANCELLATION,
                        )
                        raise
                    except Exception:
                        self._record_trace(
                            state,
                            "routing",
                            "intent",
                            TraceOutcome.FAILED,
                            time.monotonic() - routing_started,
                            failure_class=FailureClass.TERMINAL,
                        )
                        raise
                    self._record_trace(
                        state,
                        "routing",
                        "intent",
                        TraceOutcome.COMPLETED,
                        time.monotonic() - routing_started,
                    )
                    self._record_routing(routing, state)
                    if routing.evidence.status is not RoutingStatus.COMPLETED:
                        status = (
                            OrchestrationStatus.TIMEOUT
                            if routing.evidence.status is RoutingStatus.TIMEOUT
                            else OrchestrationStatus.INVALID_RESPONSE
                        )
                        raise _TurnStopped(status, routing.failure or "intent routing failed")

                tools, execution_authorization, selection = self._select_tools(
                    selected_tools,
                    active_authorization,
                    discovery_domains=discovery_domains,
                    routing=routing,
                    enabled=policy.tools_enabled,
                )
                state.tool_selection = selection
                if selected_tools and not tools:
                    self._record_trace(
                        state,
                        "tool",
                        "selection",
                        TraceOutcome.SKIPPED,
                        0.0,
                    )
                guidance = build_tool_guidance(tools, tools_enabled=policy.tools_enabled)

                if tools and self._tool_provider is None:
                    raise ToolCapabilityUnavailableError(
                        "selected tools require a provider with structured tool-calling capability"
                    )

                async def operation(messages: tuple[Message, ...]) -> str:
                    guided = self._apply_operational_guidance(messages, guidance)
                    if not tools:
                        return await self._generate_text(guided, model, policy, state, profile)
                    return await self._generate_with_tools(
                        guided,
                        model,
                        policy,
                        tools,
                        execution_authorization,
                        state,
                        profile,
                    )

                final_content = await self._conversation.run_turn(
                    session_id,
                    content,
                    operation,
                    selection_observer=record_context_selection,
                )
        except TimeoutError:
            return self._result(
                session_id,
                model,
                policy,
                OrchestrationStatus.TIMEOUT,
                None,
                "orchestration deadline exceeded",
                state,
                started_at,
            )
        except ContextLimitExceededError as error:
            return self._result(
                session_id,
                model,
                policy,
                OrchestrationStatus.CONTEXT_LIMIT,
                None,
                str(error),
                state,
                started_at,
            )
        except InvalidProviderResponseError as error:
            return self._result(
                session_id,
                model,
                policy,
                OrchestrationStatus.INVALID_RESPONSE,
                None,
                str(error),
                state,
                started_at,
            )
        except ProviderUnavailableError as error:
            return self._result(
                session_id,
                model,
                policy,
                OrchestrationStatus.PROVIDER_UNAVAILABLE,
                None,
                str(error),
                state,
                started_at,
            )
        except ProviderTimeoutError as error:
            return self._result(
                session_id,
                model,
                policy,
                OrchestrationStatus.PROVIDER_TIMEOUT,
                None,
                str(error),
                state,
                started_at,
            )
        except ProviderHTTPError as error:
            return self._result(
                session_id,
                model,
                policy,
                OrchestrationStatus.PROVIDER_HTTP_ERROR,
                None,
                str(error),
                state,
                started_at,
            )
        except InferenceError as error:
            return self._result(
                session_id,
                model,
                policy,
                OrchestrationStatus.INFERENCE_ERROR,
                None,
                str(error),
                state,
                started_at,
            )
        except _TurnStopped as stopped:
            return self._result(
                session_id,
                model,
                policy,
                stopped.status,
                None,
                stopped.failure,
                state,
                started_at,
            )

        return self._result(
            session_id,
            model,
            policy,
            OrchestrationStatus.COMPLETED,
            final_content,
            None,
            state,
            started_at,
        )

    def stream(
        self,
        session_id: UUID,
        content: str,
        *,
        model: str,
        effort: EffortLevel | None = None,
        authorization: ToolAuthorization | None = None,
        selected_tools: Iterable[str] = (),
        discovery_domains: Iterable[ToolDomain] = (),
    ) -> OrchestrationStream:
        """Start real textual streaming while rejecting combined structured tool calling."""

        level = self._default_effort if effort is None else effort
        policy = resolve_effort_policy(level, self._policies)
        active_authorization = authorization or ToolAuthorization()
        tools, _, _ = self._select_tools(
            selected_tools,
            active_authorization,
            discovery_domains=discovery_domains,
            routing=None,
            enabled=policy.tools_enabled,
        )
        guidance = build_tool_guidance(tools, tools_enabled=policy.tools_enabled)

        if not policy.streaming_enabled:
            raise ValueError("streaming is disabled by the selected effort policy")
        if tools:
            raise ValueError("streaming cannot be combined with structured tool calling")

        request_metrics: list[ContextRequestMetrics] = []
        profile = self._conversation.get_session(session_id).context_profile

        def fit_messages(messages: tuple[Message, ...]) -> tuple[Message, ...]:
            guided = self._apply_operational_guidance(messages, guidance)
            fitted, metrics = self._context.fit_text_messages(guided, profile)
            request_metrics.append(metrics)
            return fitted

        upstream = self._conversation.stream(
            session_id,
            content,
            model=model,
            thinking=policy.thinking,
            request_transformer=fit_messages,
        )
        context_metrics = ContextMetrics(upstream.context_metrics, tuple(request_metrics))
        return OrchestrationStream(
            upstream, policy.deadline_seconds, session_id, uuid4(), context_metrics
        )

    async def _generate_text(
        self,
        messages: tuple[Message, ...],
        model: str,
        policy: EffortPolicy,
        state: _MetricsState,
        profile: ContextProfile,
    ) -> str:
        if state.inferences_started >= policy.max_inferences:
            raise _TurnStopped(
                OrchestrationStatus.INFERENCE_LIMIT,
                "the inference budget was exhausted before response generation",
            )
        selected, context_metrics = self._context.fit_text_messages(messages, profile)
        state.context_requests.append(context_metrics)
        request = InferenceRequest(model, selected, policy.thinking)
        state.inferences_started += 1
        inference_started = time.monotonic()
        self._record_trace(state, "inference", "text_generation", TraceOutcome.ATTEMPTED, 0.0)
        try:
            response = await self._provider.generate(request)
        except asyncio.CancelledError:
            self._record_trace(
                state,
                "inference",
                "text_generation",
                TraceOutcome.UNCERTAIN,
                time.monotonic() - inference_started,
                failure_class=FailureClass.CANCELLATION,
            )
            raise
        except Exception:
            self._record_trace(
                state,
                "inference",
                "text_generation",
                TraceOutcome.FAILED,
                time.monotonic() - inference_started,
                failure_class=FailureClass.TERMINAL,
            )
            raise

        if not isinstance(response, InferenceResponse):
            self._record_trace(
                state,
                "inference",
                "text_generation",
                TraceOutcome.FAILED,
                time.monotonic() - inference_started,
                failure_class=FailureClass.RECOVERABLE,
            )
            raise InvalidProviderResponseError("provider returned an invalid response")

        state.inferences_completed += 1
        self._record_provider_metrics(response.metrics, state)
        self._record_trace(
            state,
            "inference",
            "text_generation",
            TraceOutcome.COMPLETED,
            time.monotonic() - inference_started,
        )
        return response.content

    async def _generate_with_tools(
        self,
        messages: tuple[Message, ...],
        model: str,
        policy: EffortPolicy,
        tools: tuple[ToolDefinition, ...],
        authorization: ToolAuthorization,
        state: _MetricsState,
        profile: ContextProfile,
    ) -> str:
        operational = tuple(
            ToolMessage(ToolMessageRole(message.role.value), message.content)
            for message in messages
        )
        active_user_index = len(operational) - 1
        seen_call_ids: set[str] = set()
        seen_operations: set[str] = set()
        executor = ToolExecutor(self._registry)
        provider = cast(ToolCallingProvider, self._tool_provider)

        while state.inferences_started < policy.max_inferences:
            operational, active_user_index, context_metrics = (
                self._context.fit_tool_messages_with_metrics(
                    operational,
                    tools,
                    active_user_index,
                    profile,
                )
            )
            state.context_requests.append(context_metrics)
            request = ToolInferenceRequest(model, operational, tools, policy.thinking)
            state.inferences_started += 1
            inference_started = time.monotonic()
            self._record_trace(state, "inference", "tool_generation", TraceOutcome.ATTEMPTED, 0.0)
            try:
                response = await provider.generate_with_tools(request)
            except asyncio.CancelledError:
                self._record_trace(
                    state,
                    "inference",
                    "tool_generation",
                    TraceOutcome.UNCERTAIN,
                    time.monotonic() - inference_started,
                    failure_class=FailureClass.CANCELLATION,
                )
                raise
            except Exception:
                self._record_trace(
                    state,
                    "inference",
                    "tool_generation",
                    TraceOutcome.FAILED,
                    time.monotonic() - inference_started,
                    failure_class=FailureClass.TERMINAL,
                )
                raise

            if not isinstance(response, ToolInferenceResponse):
                self._record_trace(
                    state,
                    "inference",
                    "tool_generation",
                    TraceOutcome.FAILED,
                    time.monotonic() - inference_started,
                    failure_class=FailureClass.RECOVERABLE,
                )
                raise InvalidProviderResponseError("tool provider returned an invalid response")

            state.inferences_completed += 1
            self._record_provider_metrics(response.metrics, state)
            self._record_trace(
                state,
                "inference",
                "tool_generation",
                TraceOutcome.COMPLETED,
                time.monotonic() - inference_started,
            )
            calls = response.tool_calls
            state.tool_proposals += len(calls)
            state.tool_calls.extend(calls)

            duplicate = any(call.call_id in seen_call_ids for call in calls)
            if duplicate:
                raise InvalidProviderResponseError(
                    "tool call identifiers must be unique across one orchestration turn"
                )

            fingerprints = tuple(self._tool_call_fingerprint(call) for call in calls)
            repeated = any(fingerprint in seen_operations for fingerprint in fingerprints)
            if repeated:
                state.repeated_tool_calls_suppressed += 1
                raise _TurnStopped(
                    OrchestrationStatus.REPEATED_TOOL_CALL,
                    "an identical tool operation was proposed more than once",
                )

            if not calls:
                return response.content
            if state.inferences_started >= policy.max_inferences:
                raise _TurnStopped(
                    OrchestrationStatus.INFERENCE_LIMIT,
                    "the final permitted inference requested additional tools",
                )
            if state.tool_proposals > policy.max_tool_calls:
                raise _TurnStopped(
                    OrchestrationStatus.TOOL_LIMIT,
                    "the proposed tool batch exceeds the remaining tool-call budget",
                )

            seen_call_ids.update(call.call_id for call in calls)
            seen_operations.update(fingerprints)
            operational = (*operational, response.as_message())

            correctable_failure = False
            for call in calls:
                self._context.fit_tool_messages(
                    operational,
                    tools,
                    active_user_index,
                    profile,
                )
                tool_started = time.monotonic()
                result = await executor.execute(call, authorization)
                state.tool_results.append(result)
                operational = (*operational, ToolMessage.from_result(result))
                self._record_tool_result(result, state)
                outcome = (
                    TraceOutcome.COMPLETED
                    if result.status is ToolResultStatus.SUCCESS
                    else TraceOutcome.FAILED
                )
                failure_class = (
                    FailureClass.AUTHORIZATION
                    if result.status is ToolResultStatus.UNAUTHORIZED
                    else FailureClass.NONE
                )
                self._record_trace(
                    state,
                    "tool",
                    "execution",
                    outcome,
                    time.monotonic() - tool_started,
                    tool_name=result.tool_name,
                    tool_status=result.status.value,
                    failure_class=failure_class,
                )
                correctable_failure = correctable_failure or result.status in {
                    ToolResultStatus.UNKNOWN_TOOL,
                    ToolResultStatus.INVALID_ARGUMENTS,
                }

            if correctable_failure:
                if state.tool_corrections_attempted >= policy.max_tool_corrections:
                    raise _TurnStopped(
                        OrchestrationStatus.TOOL_CORRECTION_LIMIT,
                        "the bounded pre-execution tool correction was unsuccessful",
                    )
                state.tool_corrections_attempted += 1

        raise _TurnStopped(
            OrchestrationStatus.INFERENCE_LIMIT,
            "the inference limit was reached before a final response",
        )

    def _select_tools(
        self,
        selected_tools: Iterable[str],
        authorization: ToolAuthorization,
        *,
        discovery_domains: Iterable[ToolDomain],
        routing: RoutingResult | None,
        enabled: bool,
    ) -> tuple[tuple[ToolDefinition, ...], ToolAuthorization, ToolSelectionEvidence]:
        if isinstance(selected_tools, str | bytes) or not isinstance(selected_tools, Iterable):
            raise TypeError("selected_tools must be an iterable of tool names")

        requested = tuple(selected_tools)
        if not all(isinstance(name, str) and name for name in requested):
            raise TypeError("selected tool names must be non-empty strings")
        if len(requested) != len(set(requested)):
            raise ValueError("selected tool names must be unique")
        if isinstance(discovery_domains, str | bytes) or not isinstance(
            discovery_domains, Iterable
        ):
            raise TypeError("discovery_domains must be an iterable of ToolDomain values")
        domains = tuple(discovery_domains)
        if not all(isinstance(domain, ToolDomain) for domain in domains):
            raise TypeError("discovery domains must contain only ToolDomain values")
        if len(domains) != len(set(domains)):
            raise ValueError("discovery domains must be unique")

        registered = self._registry.definitions()
        discovered = self._registry.discover(domains)
        route_names = {definition.name for definition in discovered}
        if routing is not None:
            decision = routing.decision
            route_names = (
                {decision.capability.value}
                if decision is not None
                and decision.intent is IntentKind.DETERMINISTIC_OPERATION
                and decision.capability is not None
                else set()
            )

        authorized = tuple(
            definition.name for definition in registered if authorization.permits(definition)
        )
        evidence = ToolSelectionEvidence(
            registered=tuple(definition.name for definition in registered),
            domain_relevant=tuple(definition.name for definition in discovered),
            explicitly_selected=requested,
            authorized=authorized,
            route_relevant=tuple(
                definition.name for definition in registered if definition.name in route_names
            ),
        )
        if not enabled:
            return (), ToolAuthorization(), evidence

        requested_names = set(requested)
        definitions = tuple(
            definition
            for definition in discovered
            if definition.name in requested_names
            and definition.name in route_names
            and authorization.permits(definition)
        )
        effective_authorization = ToolAuthorization(definition.name for definition in definitions)
        return (
            definitions,
            effective_authorization,
            replace(evidence, effective=tuple(item.name for item in definitions)),
        )

    @staticmethod
    def _tool_call_fingerprint(call: ToolCall) -> str:
        arguments = json.dumps(
            thaw_json(call.arguments),
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        return f"{call.name}:{arguments}"

    @staticmethod
    def _record_routing(routing: RoutingResult, state: _MetricsState) -> None:
        state.routing = routing
        offset = state.inferences_completed
        state.inferences_started += routing.evidence.inferences_started
        state.inferences_completed += routing.evidence.inferences_completed
        state.inference_metrics.extend(routing.evidence.inference_metrics)
        state.inference_metric_indices.extend(
            range(offset + 1, offset + len(routing.evidence.inference_metrics) + 1)
        )

    @staticmethod
    def _apply_operational_guidance(
        messages: tuple[Message, ...],
        guidance: str,
    ) -> tuple[Message, ...]:
        if not messages or messages[0].role is not MessageRole.SYSTEM:
            raise ValueError("orchestration requests require a leading system message")

        system = Message(MessageRole.SYSTEM, f"{messages[0].content}\n{guidance}")
        return (system, *messages[1:])

    @staticmethod
    def _detect_tool_provider(provider: LLMProvider) -> ToolCallingProvider | None:
        capability = getattr(provider, "generate_with_tools", None)
        return cast(ToolCallingProvider, provider) if callable(capability) else None

    @staticmethod
    def _validate_policies(
        policies: Mapping[EffortLevel, EffortPolicy],
    ) -> dict[EffortLevel, EffortPolicy]:
        if not isinstance(policies, Mapping):
            raise TypeError("effort_policies must be a mapping")

        validated = dict(policies)
        for level, policy in validated.items():
            if not isinstance(level, EffortLevel) or not isinstance(policy, EffortPolicy):
                raise TypeError("effort policies must map EffortLevel to EffortPolicy")
            if level is not policy.level:
                raise ValueError("effort policy keys must match their policy levels")

        return validated

    @staticmethod
    def _record_provider_metrics(
        metrics: InferenceMetrics | None,
        state: _MetricsState,
    ) -> None:
        if metrics is not None:
            state.inference_metrics.append(metrics)
            state.inference_metric_indices.append(state.inferences_completed)
            if metrics.prompt_eval_count is not None and state.context_requests:
                state.context_requests[-1] = replace(
                    state.context_requests[-1],
                    provider_reported_input_tokens=metrics.prompt_eval_count,
                )

    @staticmethod
    def _record_tool_result(result: ToolResult, state: _MetricsState) -> None:
        not_invoked = {
            ToolResultStatus.UNKNOWN_TOOL,
            ToolResultStatus.INVALID_ARGUMENTS,
            ToolResultStatus.UNAUTHORIZED,
        }

        if result.status not in not_invoked:
            state.handlers_invoked += 1
        if result.status is ToolResultStatus.SUCCESS:
            state.tools_succeeded += 1
        else:
            state.tools_rejected_or_failed += 1

    @staticmethod
    def _record_trace(
        state: _MetricsState,
        stage: str,
        operation: str,
        outcome: TraceOutcome,
        duration_seconds: float,
        *,
        tool_name: str | None = None,
        tool_status: str | None = None,
        failure_class: FailureClass = FailureClass.NONE,
    ) -> None:
        state.trace_events.append(
            ExecutionTraceEvent(
                stage,
                operation,
                outcome,
                max(0.0, duration_seconds),
                tool_name,
                tool_status,
                failure_class,
            )
        )

    @staticmethod
    def _result(
        session_id: UUID,
        model: str,
        policy: EffortPolicy,
        status: OrchestrationStatus,
        content: str | None,
        failure: str | None,
        state: _MetricsState,
        started_at: float,
    ) -> OrchestrationResult:
        metrics = OrchestrationMetrics(
            elapsed_seconds=time.monotonic() - started_at,
            inferences_started=state.inferences_started,
            inferences_completed=state.inferences_completed,
            tool_proposals=state.tool_proposals,
            handlers_invoked=state.handlers_invoked,
            tools_succeeded=state.tools_succeeded,
            tools_rejected_or_failed=state.tools_rejected_or_failed,
            tool_corrections_attempted=state.tool_corrections_attempted,
            repeated_tool_calls_suppressed=state.repeated_tool_calls_suppressed,
            effort=policy.level,
            thinking=policy.thinking,
            inference_metrics=tuple(state.inference_metrics),
            inference_metric_indices=tuple(state.inference_metric_indices),
            routing=state.routing.evidence if state.routing is not None else None,
            tool_selection=state.tool_selection,
            strategy=state.strategy,
            context=ContextMetrics(
                conversation=state.conversation_context,
                requests=tuple(state.context_requests),
            ),
            trace=ExecutionTrace(
                session_id,
                state.turn_id,
                status,
                classify_failure(status),
                tuple(state.trace_events),
            ),
        )
        return OrchestrationResult(
            session_id=session_id,
            model=model,
            effort=policy.level,
            status=status,
            content=content,
            tool_results=tuple(state.tool_results),
            metrics=metrics,
            failure=failure,
            tool_calls=tuple(state.tool_calls),
        )
