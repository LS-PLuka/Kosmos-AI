# ADR-0009: Establish Stage 03.1 Permission and Risk Contracts

- **Status:** Accepted
- **Decision date:** 2026-12-08

## Context

Stage 01.5 already has one trusted `ToolAuthorization` allowlist and `ToolExecutor` boundary.
The executor rejects every registered risk except `PURE`. Stage 03 needs typed permission and
lease semantics without creating a second executable path or enabling system control.

## Decision

Add immutable provider-independent contracts and a deterministic `PolicyEngine` under the existing
tool package. Decisions require an exact operation, resource, environment, risk, live lease, and
trusted revocation state. Missing and invalid authority deny. Confirmation is a distinct outcome.
The current executor adapts its trusted allowlist through the engine and remains PURE-only.

This stage does not implement authentication, durable grants, persistent revocation, a confirmation
user interface, audit persistence, secrets, emergency cancellation, or operating-system adapters.
Callers must construct policy requests from application-controlled state; model proposals and
retrieved material are untrusted data.

## Rationale and consequences

Reusing the tool boundary preserves current execution behavior and keeps the modular monolith.
The allowlist adapter is transitional and supports only named pure tools in development/test
contexts. It is not a general lease issuer. Revocation and confirmation are trusted inputs to
evaluation and do not provide durable lifecycle management. Stage 03.2–03.6 must supply the missing
identity, confirmation, lifecycle, audit, secrets, emergency, task, adapter, and validation work
before any system-control operation is executable.

## References

[Tool Calling](../tool-calling.md), [Autonomy and Permissions](../AUTONOMY-AND-PERMISSIONS.md),
[Security and Privacy](../SECURITY-AND-PRIVACY.md), [Official Roadmap](../ROADMAP.md)
