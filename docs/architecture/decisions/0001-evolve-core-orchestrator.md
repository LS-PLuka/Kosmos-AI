# ADR-0001: Evolve the Core Orchestrator as the Agent Harness

- **Status:** Accepted
- **Decision date:** 2026-12-03

## Context

Kosmos already has provider-independent Core orchestration, bounded inference and tool loops,
context preflight, cancellation, and terminal states. A separate agent framework would duplicate
ownership and weaken the modular-monolith boundary.

## Decision

Evolve the Core Orchestrator into the bounded agent harness during Stage 02B. Add task routing,
decomposition, structured inference, context construction, verification, and controlled recovery
incrementally. Keep one accountable task owner and one central authorization/execution path.

## Rationale and alternatives

This reuses verified contracts and follows KISS. A mandatory third-party framework, distributed
agents, and a competing supervisor were rejected because no current requirement justifies their
complexity, dependencies, or duplicate authority.

## Consequences

Harness work must preserve existing behavior while comparative evals justify changes. A logical
specialized role does not imply a model, process, or service. Stage 02B cannot claim the later
multi-agent, system-control, memory, or workflow capabilities.

## References

[Intelligence Architecture](../INTELLIGENCE-ARCHITECTURE.md),
[Official Roadmap](../ROADMAP.md)
