"""Deterministic context selection for conversation turns."""

from collections.abc import Sequence
from dataclasses import dataclass

from kosmos.core.config import (
    DEFAULT_CONVERSATION_MAX_CONTEXT_CHARACTERS,
    DEFAULT_CONVERSATION_MAX_HISTORY_TURNS,
)
from kosmos.core.exceptions import ContextLimitExceededError
from kosmos.intelligence.context import (
    ContextCategory,
    ContextCategoryMetrics,
    ContextPriority,
    ContextProfile,
    ContextTrust,
    estimate_tokens,
)
from kosmos.intelligence.conversation.models import ContextSelection, ContextSelectionMetrics
from kosmos.intelligence.models import Message, MessageRole

DEFAULT_MAX_HISTORY_TURNS = DEFAULT_CONVERSATION_MAX_HISTORY_TURNS
DEFAULT_MAX_CONTEXT_CHARACTERS = DEFAULT_CONVERSATION_MAX_CONTEXT_CHARACTERS
DEFAULT_MAX_CONTEXT_TOKENS = 16_384
DEFAULT_RESPONSE_RESERVE_TOKENS = 2_048


@dataclass(frozen=True, slots=True)
class ContextPolicy:
    """Select the newest continuous suffix of complete turns that fits a character budget."""

    max_history_turns: int = DEFAULT_MAX_HISTORY_TURNS
    max_context_characters: int = DEFAULT_MAX_CONTEXT_CHARACTERS
    max_context_tokens: int = DEFAULT_MAX_CONTEXT_TOKENS
    response_reserve_tokens: int = DEFAULT_RESPONSE_RESERVE_TOKENS

    def __post_init__(self) -> None:
        if isinstance(self.max_history_turns, bool) or not isinstance(self.max_history_turns, int):
            raise TypeError("max_history_turns must be an integer")

        if self.max_history_turns < 0:
            raise ValueError("max_history_turns must not be negative")

        if isinstance(self.max_context_characters, bool) or not isinstance(
            self.max_context_characters, int
        ):
            raise TypeError("max_context_characters must be an integer")

        if self.max_context_characters <= 0:
            raise ValueError("max_context_characters must be greater than zero")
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

    def select(
        self,
        *,
        system_instruction: str | None,
        history: Sequence[Message],
        current_message: Message,
        profile: ContextProfile = ContextProfile.CONVERSATIONAL,
    ) -> tuple[Message, ...]:
        """Build context without modifying the complete confirmed history."""

        return self.select_with_metrics(
            system_instruction=system_instruction,
            history=history,
            current_message=current_message,
            profile=profile,
        ).messages

    def select_with_metrics(
        self,
        *,
        system_instruction: str | None,
        history: Sequence[Message],
        current_message: Message,
        profile: ContextProfile = ContextProfile.CONVERSATIONAL,
    ) -> ContextSelection:
        """Build context and report content-only selection measurements."""

        system_message = self._create_system_message(system_instruction)
        self._validate_current_message(current_message)
        turns = self._validate_history(history)

        required_messages = tuple(
            message for message in (system_message, current_message) if message is not None
        )
        required_characters = sum(len(message.content) for message in required_messages)
        required_tokens = self._estimate_messages(required_messages)

        if required_characters > self.max_context_characters:
            raise ContextLimitExceededError(
                "system instruction and current message exceed the context character limit"
            )
        if required_tokens > self._input_token_limit:
            raise ContextLimitExceededError(
                "system instruction and current message exceed the estimated token budget"
            )

        selected_reversed: list[tuple[Message, Message]] = []
        used_characters = required_characters
        used_tokens = required_tokens
        stopped_by_characters = False
        stopped_by_tokens = False

        eligible_turns = turns[-self.max_history_turns :] if self.max_history_turns else ()

        for turn in reversed(eligible_turns):
            turn_characters = len(turn[0].content) + len(turn[1].content)
            turn_tokens = self._estimate_messages(turn)

            if used_characters + turn_characters > self.max_context_characters:
                stopped_by_characters = True
                break
            if used_tokens + turn_tokens > self._input_token_limit:
                stopped_by_tokens = True
                break

            selected_reversed.append(turn)
            used_characters += turn_characters
            used_tokens += turn_tokens

        selected_messages = tuple(
            message for turn in reversed(selected_reversed) for message in turn
        )

        messages = (
            (*selected_messages, current_message)
            if system_message is None
            else (system_message, *selected_messages, current_message)
        )
        total_turns = len(turns)
        eligible_count = len(eligible_turns)
        selected_count = len(selected_reversed)
        omitted_by_turn_limit = total_turns - eligible_count
        omitted_by_character_limit = eligible_count - selected_count if stopped_by_characters else 0
        instruction_characters = len(system_message.content) if system_message else 0
        instruction_tokens = self._estimate_messages((system_message,)) if system_message else 0
        history_messages = tuple(
            message for turn in reversed(selected_reversed) for message in turn
        )
        categories = (
            ContextCategoryMetrics(
                ContextCategory.MANDATORY_INSTRUCTION,
                ContextPriority.MANDATORY,
                ContextTrust.TRUSTED_POLICY,
                int(system_message is not None),
                0,
                instruction_characters,
                instruction_tokens,
            ),
            ContextCategoryMetrics(
                ContextCategory.CONVERSATION_HISTORY,
                ContextPriority.NORMAL,
                ContextTrust.UNTRUSTED_DATA,
                selected_count,
                total_turns - selected_count,
                sum(len(message.content) for message in history_messages),
                self._estimate_messages(history_messages),
            ),
            ContextCategoryMetrics(
                ContextCategory.CURRENT_REQUEST,
                ContextPriority.MANDATORY,
                ContextTrust.UNTRUSTED_DATA,
                1,
                0,
                len(current_message.content),
                self._estimate_messages((current_message,)),
            ),
        )
        metrics = ContextSelectionMetrics(
            total_confirmed_turns=total_turns,
            eligible_history_turns=eligible_count,
            selected_history_turns=selected_count,
            omitted_history_turns=total_turns - selected_count,
            omitted_by_turn_limit=omitted_by_turn_limit,
            omitted_by_character_limit=omitted_by_character_limit,
            character_budget=self.max_context_characters,
            selected_message_characters=used_characters,
            context_limit_reached=omitted_by_character_limit > 0 or stopped_by_tokens,
            token_budget=self._input_token_limit,
            response_reserve_tokens=self.response_reserve_tokens,
            estimated_input_tokens=used_tokens,
            estimation_limitation=estimate_tokens("").limitation,
            profile=profile,
            categories=categories,
            omitted_by_token_limit=(eligible_count - selected_count if stopped_by_tokens else 0),
            character_budget_utilization=used_characters / self.max_context_characters,
            estimated_token_budget_utilization=used_tokens / self._input_token_limit,
        )
        return ContextSelection(messages, metrics)

    @property
    def _input_token_limit(self) -> int:
        return self.max_context_tokens - self.response_reserve_tokens

    @staticmethod
    def _estimate_messages(messages: Sequence[Message | None]) -> int:
        return sum(estimate_tokens(message.content).tokens + 4 for message in messages if message)

    @staticmethod
    def _create_system_message(system_instruction: str | None) -> Message | None:
        if system_instruction is None:
            return None

        return Message(MessageRole.SYSTEM, system_instruction)

    @staticmethod
    def _validate_current_message(message: Message) -> None:
        if not isinstance(message, Message):
            raise TypeError("current_message must be a Message")

        if message.role is not MessageRole.USER:
            raise ValueError("current_message must have the USER role")

    @staticmethod
    def _validate_history(history: Sequence[Message]) -> tuple[tuple[Message, Message], ...]:
        if isinstance(history, str | bytes) or not isinstance(history, Sequence):
            raise TypeError("history must be a sequence of Message instances")

        messages = tuple(history)

        if not all(isinstance(message, Message) for message in messages):
            raise TypeError("history must contain only Message instances")

        if len(messages) % 2:
            raise ValueError("history must contain complete USER and ASSISTANT turns")

        turns: list[tuple[Message, Message]] = []

        for index in range(0, len(messages), 2):
            user_message = messages[index]
            assistant_message = messages[index + 1]

            if (
                user_message.role is not MessageRole.USER
                or assistant_message.role is not MessageRole.ASSISTANT
            ):
                raise ValueError("history must contain ordered USER and ASSISTANT turns")

            turns.append((user_message, assistant_message))

        return tuple(turns)
