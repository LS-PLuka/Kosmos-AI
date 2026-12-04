"""Deterministic integrated context budgeting for orchestration requests."""

import json
from dataclasses import dataclass

from kosmos.core.exceptions import ContextLimitExceededError
from kosmos.core.orchestration.models import ContextRequestMetrics
from kosmos.intelligence.context import (
    ContextCategory,
    ContextCategoryMetrics,
    ContextPriority,
    ContextProfile,
    ContextTrust,
    estimate_tokens,
)
from kosmos.intelligence.models import Message, MessageRole
from kosmos.intelligence.tools.models import (
    ToolDefinition,
    ToolMessage,
    ToolMessageRole,
    thaw_json,
)

DEFAULT_MAX_CONTEXT_CHARACTERS = 12_000
DEFAULT_RESPONSE_RESERVE_CHARACTERS = 2_000
DEFAULT_MAX_CONTEXT_TOKENS = 4_096
DEFAULT_RESPONSE_RESERVE_TOKENS = 1_024


@dataclass(frozen=True, slots=True)
class OrchestrationContextPolicy:
    """Fit complete confirmed turns while preserving active-turn structured data."""

    max_context_characters: int = DEFAULT_MAX_CONTEXT_CHARACTERS
    response_reserve_characters: int = DEFAULT_RESPONSE_RESERVE_CHARACTERS
    max_context_tokens: int = DEFAULT_MAX_CONTEXT_TOKENS
    response_reserve_tokens: int = DEFAULT_RESPONSE_RESERVE_TOKENS

    @classmethod
    def for_context_window(cls, max_context_tokens: int) -> "OrchestrationContextPolicy":
        """Create a policy bounded by one configured provider-independent token window."""

        if isinstance(max_context_tokens, bool) or not isinstance(max_context_tokens, int):
            raise TypeError("max_context_tokens must be an integer")
        if max_context_tokens <= 0:
            raise ValueError("max_context_tokens must be greater than zero")
        reserve = min(DEFAULT_RESPONSE_RESERVE_TOKENS, max_context_tokens // 4)
        return cls(
            max_context_tokens=max_context_tokens,
            response_reserve_tokens=reserve,
        )

    def __post_init__(self) -> None:
        for field_name in ("max_context_characters", "response_reserve_characters"):
            value = getattr(self, field_name)

            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{field_name} must be an integer")
            if value < 0:
                raise ValueError(f"{field_name} must not be negative")

        if self.max_context_characters <= 0:
            raise ValueError("max_context_characters must be greater than zero")
        if self.response_reserve_characters >= self.max_context_characters:
            raise ValueError("response reserve must be smaller than the context limit")
        for field_name in ("max_context_tokens", "response_reserve_tokens"):
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{field_name} must be an integer")
            if value < 0:
                raise ValueError(f"{field_name} must not be negative")
        if self.max_context_tokens <= 0:
            raise ValueError("max_context_tokens must be greater than zero")
        if self.response_reserve_tokens >= self.max_context_tokens:
            raise ValueError("response reserve must be smaller than the token limit")

    def ensure_text_fits(self, messages: tuple[Message, ...]) -> None:
        """Reject a textual request whose complete selected context exceeds the budget."""

        payload = [{"role": message.role.value, "content": message.content} for message in messages]
        self._ensure_size(payload)

    def fit_text_messages(
        self,
        messages: tuple[Message, ...],
        profile: ContextProfile = ContextProfile.CONVERSATIONAL,
    ) -> tuple[tuple[Message, ...], ContextRequestMetrics]:
        """Fit serialized text context by removing only oldest complete history turns."""

        selected = list(messages)
        omitted_turns = 0

        while not self._payload_fits(self._text_payload(tuple(selected))):
            history_start = int(bool(selected) and selected[0].role is MessageRole.SYSTEM)

            if history_start + 1 >= len(selected) - 1:
                raise ContextLimitExceededError(
                    "required messages exceed the orchestration context limit"
                )

            first = selected[history_start]
            second = selected[history_start + 1]
            if first.role is not MessageRole.USER or second.role is not MessageRole.ASSISTANT:
                raise ValueError("confirmed history must contain complete ordered turns")

            del selected[history_start : history_start + 2]
            omitted_turns += 1

        fitted = tuple(selected)
        payload = self._text_payload(fitted)
        metrics = self._metrics(
            "text",
            fitted,
            payload,
            omitted_turns,
            (),
            profile,
            len(fitted) - 1,
        )
        return fitted, metrics

    def fit_tool_messages(
        self,
        messages: tuple[ToolMessage, ...],
        tools: tuple[ToolDefinition, ...],
        active_user_index: int,
        profile: ContextProfile = ContextProfile.CONVERSATIONAL,
    ) -> tuple[tuple[ToolMessage, ...], int]:
        """Fit structured context while preserving the original public return contract."""

        fitted, current_index, _ = self.fit_tool_messages_with_metrics(
            messages,
            tools,
            active_user_index,
            profile,
        )
        return fitted, current_index

    def fit_tool_messages_with_metrics(
        self,
        messages: tuple[ToolMessage, ...],
        tools: tuple[ToolDefinition, ...],
        active_user_index: int,
        profile: ContextProfile = ContextProfile.CONVERSATIONAL,
    ) -> tuple[tuple[ToolMessage, ...], int, ContextRequestMetrics]:
        """Drop only the oldest complete confirmed turns until structured context fits."""

        selected = list(messages)
        current_index = active_user_index
        omitted_turns = 0

        while not self._payload_fits(self._tool_payload(tuple(selected), tools)):
            history_start = int(bool(selected) and selected[0].role is ToolMessageRole.SYSTEM)

            if history_start + 1 >= current_index:
                raise ContextLimitExceededError(
                    "required active-turn data exceeds the orchestration context limit"
                )

            first = selected[history_start]
            second = selected[history_start + 1]

            invalid_turn = (
                first.role is not ToolMessageRole.USER
                or second.role is not ToolMessageRole.ASSISTANT
            )
            if invalid_turn:
                raise ValueError("confirmed history must contain complete ordered turns")

            del selected[history_start : history_start + 2]
            current_index -= 2
            omitted_turns += 1

        fitted = tuple(selected)
        payload = self._tool_payload(fitted, tools)
        metrics = self._metrics(
            "tools",
            fitted,
            payload,
            omitted_turns,
            tools,
            profile,
            current_index,
        )
        return fitted, current_index, metrics

    def _text_payload_fits(self, messages: tuple[Message, ...]) -> bool:
        return self._payload_fits(self._text_payload(messages))

    @staticmethod
    def _text_payload(messages: tuple[Message, ...]) -> list[dict[str, str]]:
        return [{"role": message.role.value, "content": message.content} for message in messages]

    def _tool_payload_fits(
        self,
        messages: tuple[ToolMessage, ...],
        tools: tuple[ToolDefinition, ...],
    ) -> bool:
        return self._payload_fits(self._tool_payload(messages, tools))

    @staticmethod
    def _tool_payload(
        messages: tuple[ToolMessage, ...],
        tools: tuple[ToolDefinition, ...],
    ) -> dict[str, object]:
        message_payloads = []

        for message in messages:
            payload: dict[str, object] = {
                "role": message.role.value,
                "content": message.content,
            }
            if message.tool_calls:
                payload["tool_calls"] = [
                    {
                        "id": call.call_id,
                        "name": call.name,
                        "arguments": thaw_json(call.arguments),
                    }
                    for call in message.tool_calls
                ]
            if message.tool_name is not None:
                payload["tool_name"] = message.tool_name

            message_payloads.append(payload)

        return {
            "messages": message_payloads,
            "tools": [tool.to_provider_schema() for tool in tools],
        }

    def _metrics(
        self,
        request_kind: str,
        messages: tuple[Message, ...] | tuple[ToolMessage, ...],
        payload: object,
        omitted_turns: int,
        tools: tuple[ToolDefinition, ...],
        profile: ContextProfile,
        active_user_index: int,
    ) -> ContextRequestMetrics:
        serialized = self._serialize(payload)
        tool_schemas = (
            self._serialize([tool.to_provider_schema() for tool in tools]) if tools else ""
        )
        estimated_tokens = estimate_tokens(serialized).tokens
        system_count = int(bool(messages) and messages[0].role.value == "system")
        tool_exchange_count = sum(
            int(
                bool(getattr(message, "tool_calls", ()))
                or bool(getattr(message, "tool_name", None))
            )
            for message in messages
        )
        history_turns = max((active_user_index - system_count) // 2, 0)
        categories = (
            ContextCategoryMetrics(
                ContextCategory.MANDATORY_INSTRUCTION,
                ContextPriority.MANDATORY,
                ContextTrust.TRUSTED_POLICY,
                system_count,
                0,
                len(messages[0].content) if system_count else 0,
                estimate_tokens(messages[0].content).tokens if system_count else 0,
            ),
            ContextCategoryMetrics(
                ContextCategory.CONVERSATION_HISTORY,
                ContextPriority.NORMAL,
                ContextTrust.UNTRUSTED_DATA,
                history_turns,
                omitted_turns,
                sum(len(item.content) for item in messages[system_count:active_user_index]),
                sum(
                    estimate_tokens(item.content).tokens
                    for item in messages[system_count:active_user_index]
                ),
            ),
            ContextCategoryMetrics(
                ContextCategory.CURRENT_REQUEST,
                ContextPriority.MANDATORY,
                ContextTrust.UNTRUSTED_DATA,
                int(bool(messages)),
                0,
                len(messages[active_user_index].content) if messages else 0,
                estimate_tokens(messages[active_user_index].content).tokens if messages else 0,
            ),
            ContextCategoryMetrics(
                ContextCategory.TOOL_SCHEMA,
                ContextPriority.HIGH,
                ContextTrust.TRUSTED_POLICY,
                len(tools),
                0,
                len(tool_schemas),
                estimate_tokens(tool_schemas).tokens,
            ),
            ContextCategoryMetrics(
                ContextCategory.TOOL_EXCHANGE,
                ContextPriority.MANDATORY,
                ContextTrust.UNTRUSTED_DATA,
                tool_exchange_count,
                0,
                sum(
                    len(item.content)
                    for item in messages
                    if getattr(item, "tool_calls", ()) or getattr(item, "tool_name", None)
                ),
                sum(
                    estimate_tokens(item.content).tokens
                    for item in messages
                    if getattr(item, "tool_calls", ()) or getattr(item, "tool_name", None)
                ),
            ),
        )
        return ContextRequestMetrics(
            request_kind=request_kind,
            character_budget=self._input_limit,
            serialized_request_characters=self._serialized_size(payload),
            selected_message_characters=sum(len(message.content) for message in messages),
            response_reserve_characters=self.response_reserve_characters,
            omitted_history_turns=omitted_turns,
            context_limit_reached=omitted_turns > 0,
            token_budget=self._input_token_limit,
            estimated_input_tokens=estimated_tokens,
            response_reserve_tokens=self.response_reserve_tokens,
            estimation_limitation=estimate_tokens("").limitation,
            profile=profile,
            categories=categories,
            character_budget_utilization=self._serialized_size(payload) / self._input_limit,
            estimated_token_budget_utilization=estimated_tokens / self._input_token_limit,
        )

    def _ensure_size(self, payload: object) -> None:
        if not self._payload_fits(payload):
            raise ContextLimitExceededError(
                "required messages exceed the orchestration context limit"
            )

    @property
    def _input_limit(self) -> int:
        return self.max_context_characters - self.response_reserve_characters

    @property
    def _input_token_limit(self) -> int:
        return self.max_context_tokens - self.response_reserve_tokens

    def _payload_fits(self, payload: object) -> bool:
        serialized = self._serialize(payload)
        return (
            len(serialized) <= self._input_limit
            and estimate_tokens(serialized).tokens <= self._input_token_limit
        )

    @staticmethod
    def _serialized_size(payload: object) -> int:
        return len(OrchestrationContextPolicy._serialize(payload))

    @staticmethod
    def _serialize(payload: object) -> str:
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
