# ADR-0003: Keep Structured Inference Provider-Independent and Optional

- **Status:** Accepted
- **Decision date:** 2026-12-03

## Context

Intent routing and internal tasks benefit from validated structures, but provider features differ
and conversational generation does not always need a schema.

## Decision

Define optional Kosmos structured-inference contracts with bounded schemas, deterministic
validation, explicit invalid-output behavior, ambiguity handling, and bounded correction. Provider
adapters translate only when capable. Deterministic routes bypass inference where possible.

## Rationale and alternatives

Embedding Ollama schemas in business logic was rejected because it violates provider independence.
Making all responses structured was rejected because it adds cost and rigidity without universal
benefit. Parsing executable meaning from model prose was rejected as unsafe.

## Consequences

Text-only providers remain valid. A structurally valid result remains untrusted and cannot prove
facts, identity, permission, execution, or verification.

## References

[Intelligence Architecture](../INTELLIGENCE-ARCHITECTURE.md),
[Tool Calling](../tool-calling.md)
