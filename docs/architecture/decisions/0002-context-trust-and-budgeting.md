# ADR-0002: Use Task-Specific Context with Explicit Trust

- **Status:** Accepted
- **Decision date:** 2026-12-03

## Context

The implemented character budgets are safe but cannot accurately represent provider tokens or
select task-relevant evidence. Future memory, tools, documents, and delegation increase injection
and capacity risks.

## Decision

Construct context per inference from labeled sources, preserve trusted instructions and required
active state, reserve response capacity, and measure token usage where supported. Treat history,
memory, retrieval, tools, documents, and external responses as untrusted data. Benchmark exact
allocations before changing defaults.

## Rationale and alternatives

Injecting complete history or fixed universal prompt sections was rejected as wasteful and unsafe.
Prescribing a fixed token split now was rejected because it lacks model and dataset evidence.

## Consequences

Context selection becomes observable and testable. Summaries remain derived, fallible artifacts
with provenance; they neither become trusted instructions nor persistent memory automatically.

## References

[Context Engineering](../CONTEXT-ENGINEERING.md),
[Security and Privacy](../SECURITY-AND-PRIVACY.md)
