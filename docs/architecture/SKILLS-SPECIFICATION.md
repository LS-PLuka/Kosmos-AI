# Skills Specification

## Status and purpose

This is a future declarative architecture, not an implemented parser or runtime. A Skill describes
a reusable workflow that Kosmos can validate, explain, authorize, execute, and audit. It is not an
agent, plugin binary, shell script, or permission grant.

Simple on-demand specialization may precede the general declarative runtime: a versioned internal
procedure can define instructions, required capabilities, permissions, inputs, completion criteria,
budgets, and bounded failure behavior and be invoked explicitly by the existing harness. This does
not require a workflow language, registry service, scheduler, or general graph engine. Stage 10
remains responsible for consolidating the broader Skill Registry, workflow execution, ecosystem,
suggestion lifecycle, and cross-platform model.

## Design rules

- Each Skill has a stable name and semantic version and is immutable once registered at a version.
- Triggers make a workflow eligible; they never authorize it.
- Required permissions declare the maximum requested scope. The Policy Engine computes the smaller
  effective scope for each run and each step.
- Steps use registered typed operations or nested Skills, not arbitrary code.
- Parameters have types, validation, defaults where safe, sensitivity labels, and source rules.
- Timeouts, resource budgets, retry limits, and concurrency are explicit and bounded.
- Failure handling declares stop, continue, retry, compensate, or request-user-decision behavior.
- Confirmation requirements may make policy stricter but can never weaken central policy.
- Results distinguish observations, recommendations, attempted actions, completed actions, and
  verified outcomes with evidence references.
- Completion criteria state the required artifacts, checks, evidence, and permitted partial
  outcomes; model confidence alone cannot mark a Skill complete.
- Registrations, version changes, trigger activation, and permission changes require user approval.

The Skill Registry validates definitions and provenance. The Workflow Engine instantiates approved
versions. The Task Scheduler determines eligibility, the Task Manager owns lifecycle, the Policy
Engine authorizes every operation, and the Audit Engine records decisions and outcomes. The
Emergency Controller may cancel any run. Agent roles may help plan or interpret a run but cannot
alter the definition or effective authorization.

Every invocation is bounded to a version, purpose, input and output schema, capability set,
effective permissions, context scope, time and resource budget, and terminal condition. Missing
capabilities, denied permissions, invalid outputs, cancellation, exhausted budgets, and partial
completion remain explicit states rather than implicit retries or fallback.

## Declarative fields

| Field | Meaning |
| --- | --- |
| `name`, `version`, `description` | Identity, compatibility, and user-facing purpose |
| `triggers` | Manual, scheduled, or typed event eligibility |
| `parameters` | Typed inputs, constraints, sensitivity, and defaults |
| `permissions` | Requested capabilities, tools, environments, data, and maximum autonomy |
| `steps` | Ordered operations with explicit inputs and result bindings |
| `timeout` | Maximum workflow and optional step durations |
| `failure` | Retry, stop, compensation, continuation, and escalation rules |
| `confirmations` | Planned checkpoints and summaries; policy may add more |
| `results` | Typed outputs, evidence, verification state, and presentation rules |

## Illustrative example

The syntax is illustrative and intentionally does not select a future parser:

```yaml
name: production-health-check
version: 1.0.0
description: Collect and summarize read-only production health evidence.
triggers:
  - type: manual
parameters:
  environment:
    type: enum
    values: [production]
permissions:
  autonomy_maximum: 2
  environment: production
  operations:
    - monitoring.read
    - incidents.history.read
timeout: 5m
steps:
  - id: collect
    uses: monitoring.collect-health
    with:
      environment: ${parameters.environment}
  - id: correlate
    uses: incidents.correlate-history
    with:
      evidence: ${steps.collect.evidence}
confirmations: []
failure:
  default: stop-and-report-partial
results:
  include: [health-summary, evidence-references, uncertainty, recommendations]
  forbid: [production-mutation]
```

The example requests consultative, read-only production access. It cannot remediate, disclose
credentials, or gain execution authority by changing its text.

## Representative Skills

| Skill | Intended workflow and principal safeguards |
| --- | --- |
| Prepare development environment | Inspect project instructions, verify prerequisites, and propose or run approved setup; no silent installation or licensing bypass |
| Review project | Map structure, run authorized analysis, and report evidence without modifying maintainer-controlled history |
| Production health check | Collect read-only health evidence, correlate history, and recommend next steps without remediation |
| Daily briefing | Assemble authorized calendar, tasks, reminders, and alerts with source and privacy controls |
| Focus mode | Apply reversible notification and resource preferences for a bounded period with emergency bypass |
| Gaming mode | Apply reversible performance and notification preferences to allowlisted applications |
| Security audit | Run scoped read-only checks, protect findings, and require separate authorization for changes |
| Backup verification | Check freshness, integrity evidence, and restore-test status without exposing backup content |
| AWS health check | Use a read-only scoped role to summarize health, budgets, and cost anomalies by account and region |
| Shutdown routine | Save or verify approved state, stop allowlisted applications, and require final confirmation before system shutdown |

## Suggestion and lifecycle

Kosmos may eventually detect repeated, successfully authorized workflows and suggest a draft Skill.
The suggestion must show observed repetition, proposed parameters, triggers, permissions, steps,
failure behavior, and risks. It remains inert until the user reviews and approves registration.
Adding a trigger, widening data or environment scope, increasing autonomy, or changing an operation
creates a new version and requires approval. Users can disable, revoke, inspect, export, and remove
Skills subject to audit-retention policy.

See [Autonomy and Permissions](AUTONOMY-AND-PERMISSIONS.md), the
[Multi-Agent Architecture](MULTI-AGENT-ARCHITECTURE.md), and the
[Capabilities Roadmap](CAPABILITIES-ROADMAP.md).
