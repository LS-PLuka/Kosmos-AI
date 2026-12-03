# ADR-0004: Keep Tool Authority and Execution Deterministic

- **Status:** Accepted
- **Decision date:** 2026-12-03

## Context

Models can select tools and propose arguments but cannot be trusted to validate permissions,
execute effects, or report success without software evidence.

## Decision

Preserve the registry, executor, provider-capability, schema-validation, risk, and authorization
boundaries. Future discovery filters by domain and relevance before authorization intersection.
Only executor evidence supports an execution claim. Retry, replay, and idempotency are explicit per
operation.

## Rationale and alternatives

Direct model-to-shell access, schema-only authorization, and treating model prose as completion
were rejected. A mandatory replacement tool framework was rejected because existing boundaries are
cohesive and tested.

## Consequences

New effectful tools require concrete authorization, uncertain-outcome, replay, and verification
policies. Registration and model visibility never grant permission.

## References

[Tool Calling](../tool-calling.md),
[Autonomy and Permissions](../AUTONOMY-AND-PERMISSIONS.md)
