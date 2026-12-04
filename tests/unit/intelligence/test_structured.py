"""Deterministic tests for provider-independent structured output contracts."""

import pytest

from kosmos.intelligence.context import ContextProfile
from kosmos.intelligence.models import Message, MessageRole
from kosmos.intelligence.structured import (
    StructuredInferenceRequest,
    StructuredOutputSchema,
    decode_and_validate_structured_output,
)


def _schema() -> StructuredOutputSchema:
    return StructuredOutputSchema(
        "decision",
        {
            "type": "object",
            "properties": {
                "kind": {"type": "string", "enum": ["one", "two"]},
                "count": {"type": "integer"},
                "safe": {"type": "boolean"},
            },
            "required": ["kind", "count", "safe"],
            "additionalProperties": False,
        },
    )


def test_validates_required_types_enums_and_unexpected_properties() -> None:
    schema = _schema()
    result = decode_and_validate_structured_output(
        '{"kind":"one","count":2,"safe":true}',
        schema,
    )

    assert dict(result) == {"kind": "one", "count": 2, "safe": True}

    invalid = (
        '{"kind":"one","count":2}',
        '{"kind":"one","count":true,"safe":true}',
        '{"kind":"three","count":2,"safe":true}',
        '{"kind":"one","count":2,"safe":true,"permission":"grant"}',
        "not-json",
    )
    for content in invalid:
        with pytest.raises(ValueError):
            decode_and_validate_structured_output(content, schema)


@pytest.mark.parametrize(
    "schema",
    [
        {"type": "string"},
        {
            "type": "object",
            "properties": {},
            "required": ["missing"],
            "additionalProperties": False,
        },
        {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": True,
        },
        {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
            "permission": "all",
        },
    ],
)
def test_rejects_invalid_or_authority_expanding_schemas(schema: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        StructuredOutputSchema("invalid", schema)


def test_structured_request_requires_specialized_internal_profile() -> None:
    messages = (Message(MessageRole.USER, "classify"),)

    request = StructuredInferenceRequest("model", messages, _schema())

    assert request.context_profile is ContextProfile.SPECIALIZED_INTERNAL
    with pytest.raises(ValueError, match="specialized_internal"):
        StructuredInferenceRequest(
            "model",
            messages,
            _schema(),
            context_profile=ContextProfile.CONVERSATIONAL,
        )
