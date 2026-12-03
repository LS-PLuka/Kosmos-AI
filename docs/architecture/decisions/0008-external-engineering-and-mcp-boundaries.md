# ADR-0008: Adapt External Engineering and MCP Through Central Policy

- **Status:** Accepted
- **Decision date:** 2026-12-03

## Context

Agents-PedroLuka must remain independently useful, and MCP may provide interoperability. Either
could duplicate Kosmos orchestration or become an unintended authorization path.

## Decision

Stage 03B matures Agents-PedroLuka and its versioned contract independently; Stage 04 implements
the Kosmos consumer. MCP remains an optional adapter whose tools pass through native discovery,
validation, authorization, execution, evidence, and audit boundaries. Evaluate a client only for a
concrete Stage 04 use case; defer a server until a consumer justifies it.

## Rationale and alternatives

Absorbing Agents-PedroLuka, duplicating its coordination in Kosmos, trusting contract messages, and
treating MCP as an internal tool authority were rejected. Broad protocol implementation without a
use case was rejected under YAGNI.

## Consequences

External outputs remain untrusted evidence and cannot widen scope. Kosmos keeps central identity,
policy, audit, cancellation, and emergency authority. Broader integrations remain in Stage 08.

## References

[Multi-Agent Architecture](../MULTI-AGENT-ARCHITECTURE.md),
[MCP Interoperability](../MCP-INTEROPERABILITY.md),
[Official Roadmap](../ROADMAP.md)
