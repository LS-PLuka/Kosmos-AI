"""Provider-independent context classification and conservative token estimation."""

import math
import re
from dataclasses import dataclass
from enum import Enum, IntEnum


class ContextCategory(str, Enum):
    """Stable source categories used to explain context composition."""

    MANDATORY_INSTRUCTION = "mandatory_instruction"
    CURRENT_REQUEST = "current_request"
    CONVERSATION_HISTORY = "conversation_history"
    TOOL_SCHEMA = "tool_schema"
    TOOL_EXCHANGE = "tool_exchange"
    OUTPUT_REQUIREMENT = "output_requirement"


class ContextPriority(IntEnum):
    """Selection priority; mandatory content is never silently truncated."""

    OPTIONAL = 10
    NORMAL = 20
    HIGH = 30
    MANDATORY = 40


class ContextTrust(str, Enum):
    """Whether content may provide instructions or must remain untrusted data."""

    TRUSTED_POLICY = "trusted_policy"
    UNTRUSTED_DATA = "untrusted_data"


class ContextProfile(str, Enum):
    """Minimum instruction profile for the inference responsibility."""

    CONVERSATIONAL = "conversational"
    SPECIALIZED_INTERNAL = "specialized_internal"


class TokenCountMethod(str, Enum):
    """Distinguish preventive estimates from provider-reported actual usage."""

    CONSERVATIVE_ESTIMATE_V1 = "conservative_estimate_v1"
    PROVIDER_REPORTED = "provider_reported"


@dataclass(frozen=True, slots=True)
class TokenEstimate:
    """A preventive estimate which deliberately does not claim tokenizer equivalence."""

    tokens: int
    method: TokenCountMethod = TokenCountMethod.CONSERVATIVE_ESTIMATE_V1
    exact: bool = False
    limitation: str = (
        "Model tokenizer unavailable before inference; estimate may differ from provider usage."
    )


@dataclass(frozen=True, slots=True)
class ContextCategoryMetrics:
    """Content-free measurements for one context source category."""

    category: ContextCategory
    priority: ContextPriority
    trust: ContextTrust
    selected_items: int
    omitted_items: int
    selected_characters: int
    estimated_tokens: int


_LEXICAL_UNIT = re.compile(r"[\w]+|[^\w\s]", re.UNICODE)


def estimate_tokens(text: str) -> TokenEstimate:
    """Estimate tokens conservatively without importing a model-specific tokenizer.

    The estimate takes the larger of a UTF-8 byte allowance and a doubled lexical
    approximation. It intentionally preserves headroom for multilingual text,
    punctuation-heavy schemas, and technical identifiers.
    """

    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not text:
        return TokenEstimate(0)

    byte_allowance = math.ceil(len(text.encode("utf-8")) / 3)
    lexical_units = 0
    for unit in _LEXICAL_UNIT.findall(text):
        lexical_units += math.ceil(len(unit) / 4) if unit.isalnum() else 1
    lexical_allowance = math.ceil(lexical_units * 3 / 2)
    return TokenEstimate(max(byte_allowance, lexical_allowance, 1))
