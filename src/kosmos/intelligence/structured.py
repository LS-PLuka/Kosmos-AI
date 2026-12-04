"""Provider-independent contracts and validation for bounded structured inference."""

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

from kosmos.intelligence.context import ContextProfile
from kosmos.intelligence.models import InferenceMetrics, Message
from kosmos.intelligence.tools.models import FrozenJSON, JSONValue, thaw_json

_MAX_SCHEMA_BYTES = 16_384
_MAX_OUTPUT_BYTES = 16_384
_MAX_DEPTH = 8
_SUPPORTED_TYPES = {"array", "boolean", "integer", "number", "object", "string"}


@dataclass(frozen=True, slots=True)
class StructuredOutputSchema:
    """A validated, immutable JSON Schema subset with an object root."""

    name: str
    schema: Mapping[str, FrozenJSON]

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("structured output schema name must be non-empty text")
        if not isinstance(self.schema, Mapping):
            raise TypeError("structured output schema must be an object")

        frozen = _freeze_json(dict(self.schema))
        if not isinstance(frozen, Mapping):
            raise TypeError("structured output schema must be an object")
        _validate_schema_node(frozen, path="$", depth=0)
        if frozen.get("type") != "object":
            raise ValueError("structured output schema root type must be object")
        if _json_size(frozen) > _MAX_SCHEMA_BYTES:
            raise ValueError("structured output schema exceeds the size limit")
        object.__setattr__(self, "name", self.name.strip())
        object.__setattr__(self, "schema", frozen)

    def to_provider_schema(self) -> dict[str, JSONValue]:
        """Return a mutable JSON-compatible schema for a provider adapter."""

        value = thaw_json(self.schema)
        if not isinstance(value, dict):
            raise AssertionError("validated structured output schema is not an object")
        return value

    def validate(self, value: object) -> Mapping[str, FrozenJSON]:
        """Validate untrusted output and return a recursively immutable object."""

        if _json_size(value) > _MAX_OUTPUT_BYTES:
            raise ValueError("structured output exceeds the size limit")
        _validate_value(value, self.schema, path="$", depth=0)
        frozen = _freeze_json(value)
        if not isinstance(frozen, Mapping):
            raise ValueError("structured output must be an object")
        return frozen


@dataclass(frozen=True, slots=True)
class StructuredInferenceRequest:
    """One optional structured inference request with an explicit internal profile."""

    model: str
    messages: tuple[Message, ...]
    output_schema: StructuredOutputSchema
    thinking: bool | None = None
    context_profile: ContextProfile = ContextProfile.SPECIALIZED_INTERNAL

    def __post_init__(self) -> None:
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("model must be non-empty text")
        if isinstance(self.messages, str | bytes) or not isinstance(self.messages, Sequence):
            raise TypeError("messages must be a sequence of Message instances")
        messages = tuple(self.messages)
        if not messages or not all(isinstance(message, Message) for message in messages):
            raise ValueError("messages must contain Message instances")
        if not isinstance(self.output_schema, StructuredOutputSchema):
            raise TypeError("output_schema must be StructuredOutputSchema")
        if self.thinking is not None and not isinstance(self.thinking, bool):
            raise TypeError("thinking must be a boolean or None")
        if self.context_profile is not ContextProfile.SPECIALIZED_INTERNAL:
            raise ValueError("structured internal inference requires specialized_internal profile")
        object.__setattr__(self, "model", self.model.strip())
        object.__setattr__(self, "messages", messages)


@dataclass(frozen=True, slots=True)
class StructuredInferenceResponse:
    """A validated structured value plus optional provider measurements."""

    model: str
    data: Mapping[str, FrozenJSON]
    metrics: InferenceMetrics | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("model must be non-empty text")
        if not isinstance(self.data, Mapping):
            raise TypeError("structured response data must be an object")
        frozen = _freeze_json(dict(self.data))
        if not isinstance(frozen, Mapping):
            raise TypeError("structured response data must be an object")
        if self.metrics is not None and not isinstance(self.metrics, InferenceMetrics):
            raise TypeError("metrics must be InferenceMetrics or None")
        object.__setattr__(self, "model", self.model.strip())
        object.__setattr__(self, "data", frozen)


def decode_and_validate_structured_output(
    content: str,
    schema: StructuredOutputSchema,
) -> Mapping[str, FrozenJSON]:
    """Decode one JSON document and validate it against the bounded schema subset."""

    if not isinstance(content, str):
        raise TypeError("structured output content must be a string")
    try:
        value = json.loads(content)
    except json.JSONDecodeError as error:
        raise ValueError("structured output is not valid JSON") from error
    return schema.validate(value)


def _validate_schema_node(schema: Mapping[str, FrozenJSON], *, path: str, depth: int) -> None:
    if depth > _MAX_DEPTH:
        raise ValueError("structured output schema exceeds the nesting limit")
    allowed_keywords = {"additionalProperties", "enum", "items", "properties", "required", "type"}
    unexpected = set(schema) - allowed_keywords
    if unexpected:
        raise ValueError(f"unsupported schema keywords at {path}: {sorted(unexpected)}")

    value_type = schema.get("type")
    if value_type not in _SUPPORTED_TYPES:
        raise ValueError(f"schema type at {path} is unsupported")

    enum = schema.get("enum")
    if enum is not None:
        if not isinstance(enum, tuple) or not enum:
            raise ValueError(f"schema enum at {path} must be a non-empty array")
        for item in enum:
            _validate_primitive(item, value_type, path)

    if value_type == "object":
        properties = schema.get("properties")
        required = schema.get("required")
        if not isinstance(properties, Mapping):
            raise ValueError(f"object schema at {path} requires properties")
        if not isinstance(required, tuple) or not all(isinstance(item, str) for item in required):
            raise ValueError(f"object schema at {path} requires a string required array")
        if len(required) != len(set(required)) or not set(required).issubset(properties):
            raise ValueError(f"object schema required fields at {path} are invalid")
        if schema.get("additionalProperties") is not False:
            raise ValueError(f"object schema at {path} must deny additional properties")
        for name, child in properties.items():
            if not isinstance(name, str) or not name:
                raise ValueError(f"object property name at {path} is invalid")
            if not isinstance(child, Mapping):
                raise ValueError(f"object property schema at {path}.{name} is invalid")
            _validate_schema_node(child, path=f"{path}.{name}", depth=depth + 1)
    elif value_type == "array":
        items = schema.get("items")
        if not isinstance(items, Mapping):
            raise ValueError(f"array schema at {path} requires items")
        _validate_schema_node(items, path=f"{path}[]", depth=depth + 1)
    elif set(schema) - {"enum", "type"}:
        raise ValueError(f"primitive schema at {path} contains invalid constraints")


def _validate_value(
    value: object,
    schema: Mapping[str, FrozenJSON],
    *,
    path: str,
    depth: int,
) -> None:
    if depth > _MAX_DEPTH:
        raise ValueError("structured output exceeds the nesting limit")
    value_type = schema["type"]
    if not isinstance(value_type, str):
        raise AssertionError("validated schema type is not text")
    _validate_primitive(value, value_type, path)

    enum = schema.get("enum")
    if isinstance(enum, tuple) and value not in enum:
        raise ValueError(f"structured output value at {path} is not allowed")

    if value_type == "object":
        if not isinstance(value, Mapping):
            raise ValueError(f"structured output at {path} must be an object")
        properties = schema["properties"]
        required = schema["required"]
        if not isinstance(properties, Mapping) or not isinstance(required, tuple):
            raise AssertionError("validated object schema is invalid")
        missing = set(required) - set(value)
        if missing:
            raise ValueError(
                f"structured output at {path} misses required fields: {sorted(missing)}"
            )
        unexpected = set(value) - set(properties)
        if unexpected:
            raise ValueError(
                f"structured output at {path} has unexpected fields: {sorted(unexpected)}"
            )
        for name, child_value in value.items():
            child_schema = properties[name]
            if not isinstance(child_schema, Mapping):
                raise AssertionError("validated property schema is invalid")
            _validate_value(child_value, child_schema, path=f"{path}.{name}", depth=depth + 1)
    elif value_type == "array":
        if not isinstance(value, list | tuple):
            raise ValueError(f"structured output at {path} must be an array")
        items = schema["items"]
        if not isinstance(items, Mapping):
            raise AssertionError("validated array schema is invalid")
        for index, item in enumerate(value):
            _validate_value(item, items, path=f"{path}[{index}]", depth=depth + 1)


def _validate_primitive(value: object, value_type: str, path: str) -> None:
    valid = {
        "array": isinstance(value, list | tuple),
        "boolean": isinstance(value, bool),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(value),
        "object": isinstance(value, Mapping),
        "string": isinstance(value, str),
    }[value_type]
    if not valid:
        raise ValueError(f"structured output at {path} must have type {value_type}")


def _freeze_json(value: object, *, depth: int = 0) -> FrozenJSON:
    if depth > _MAX_DEPTH:
        raise ValueError("JSON value exceeds the nesting limit")
    if value is None or isinstance(value, str | bool):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    if isinstance(value, list | tuple):
        return tuple(_freeze_json(item, depth=depth + 1) for item in value)
    if isinstance(value, Mapping):
        frozen: dict[str, FrozenJSON] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("JSON object keys must be strings")
            frozen[key] = _freeze_json(item, depth=depth + 1)
        return MappingProxyType(frozen)
    raise TypeError("value is not JSON-compatible")


def _json_size(value: object) -> int:
    try:
        serializable = thaw_json(value) if isinstance(value, Mapping | tuple) else value
        encoded = json.dumps(
            serializable,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        )
    except (TypeError, ValueError) as error:
        raise ValueError("value is not valid JSON") from error
    return len(encoded.encode("utf-8"))
