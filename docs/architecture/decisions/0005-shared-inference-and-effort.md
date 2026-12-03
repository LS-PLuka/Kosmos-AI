# ADR-0005: Share Inference Resources and Evaluate Effort Policies

- **Status:** Accepted
- **Decision date:** 2026-12-03

## Context

Target hardware cannot assume one model instance per role. Existing effort levels already bound
thinking, inference, tools, time, and streaming but need behavioral and performance evidence.

## Decision

Share provider resources through bounded scheduling and treat roles as profiles by default. Evolve
effort strategies across context, thinking, planning, retrieval readiness, inference, tools,
verification, time, and resources only after comparative evaluation. Effort never expands
permission.

## Rationale and alternatives

Always-loaded specialized models and effort-based authorization were rejected for resource and
security reasons. Immediate retuning without a baseline was rejected because it would hide whether
changes improve task success.

## Consequences

Current functional defaults remain until measured replacement. Graceful degradation reduces
optional work or returns an explicit partial result; it does not select a remote provider silently.

## References

[Effort Levels](../effort-levels.md),
[Evaluation and Observability](../EVALUATION-AND-OBSERVABILITY.md)
