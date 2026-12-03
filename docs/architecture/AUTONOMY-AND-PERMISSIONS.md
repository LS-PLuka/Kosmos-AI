# Autonomy and Permissions

## Status and governing rule

This document defines the approved authorization direction for future capabilities. The runtime
does not yet implement this complete model. It extends, without replacing, the existing
[Security and Privacy Principles](SECURITY-AND-PRIVACY.md).

> The AI interprets intent. Deterministic software validates and executes operations.

An LLM may classify intent, explain a decision, or propose an action. It cannot authenticate a
user, grant permission, widen scope, handle unrestricted credentials, or establish that an action
succeeded. No unrestricted execution mode exists.

## Autonomy levels

| Level | Name | Permitted behavior |
| --- | --- | --- |
| 0 | Manual | Kosmos responds only to direct interaction and does not observe or execute in the background |
| 1 | Observation | Kosmos collects explicitly authorized signals and reports evidence without recommending or changing state |
| 2 | Consultative | Kosmos analyzes evidence and recommends plans; execution remains manual |
| 3 | Assisted execution | Kosmos prepares an exact operation and requires approval at execution time |
| 4 | Delegated execution | Kosmos may execute within narrow, preauthorized boundaries, budgets, duration, and revocation controls |

Autonomy is assigned to a capability and tool in a named environment for a defined data scope and
risk class. It is not a global user setting and never follows from an effort level, agent role,
voice trigger, facial match, or successful authentication alone.

## Deterministic authorization decision

Every executable request becomes an immutable proposal containing the actor, authenticated subject,
origin, purpose, capability, tool, normalized arguments, target environment, data classification,
risk, expected effects, reversibility, required credential scope, and evidence provenance. The
Policy Engine evaluates that proposal against:

- current identity and authentication strength;
- capability, tool, target, environment, time, and resource boundaries;
- effective autonomy level and unexpired grants;
- production isolation, network, data-export, and provider policies;
- confirmation, dual-control, or maintainer-only requirements;
- rate, cost, concurrency, and duration budgets; and
- emergency-stop, cancellation, and degraded-service state.

The result is allow, deny, or require confirmation, with a stable reason and audit reference.
Execution receives a short-lived, single-purpose authorization lease. Any material argument,
target, data, cost, or effect change requires reevaluation. Scheduling, delegation, a Skill, or a
previous successful action cannot reuse permission implicitly.

## Delegated engineering authority

Stage 03B plans a versioned boundary for the independent
[Agents-PedroLuka](https://github.com/LS-PLuka/Agents-PedroLuka) project. Standalone native and
standalone orchestrated use follow that project's explicit local configuration and permission
model. Kosmos-delegated use begins only in Stage 04 and remains subject to the Kosmos authorization
decision described above.

For Kosmos-delegated work, the accepted task envelope identifies the repository and workspace,
purpose, allowed tools and operations, provider and disclosed data, environment, resource and token
budgets, deadline, quality gates, artifact policy, and cancellation channel. Agents-PedroLuka may
coordinate work inside that envelope but cannot extend it, reuse it for another task, or translate
its internal approval into Kosmos authorization. Kosmos remains the sole policy, audit, and
emergency authority for its task; the integration contract is a transport boundary, not an
authorization channel.

Progress, handoffs, quality reports, and artifacts return as untrusted evidence. Kosmos validates
contract version, provenance, declared effects, repository scope, quality-gate results, and artifact
boundaries before accepting or applying them. Any expanded scope, new external recipient, material
artifact effect, expired lease, or provider change requires a new deterministic decision and, when
applicable, fresh confirmation. Unsupported versions, lost cancellation, or unverifiable results
fail closed.

## Risk and confirmation

Pure deterministic computation may run without confirmation. Read-only access still requires data
and environment authorization. State-changing actions should prefer a preview and reversible path.
Sensitive operations require a clear summary of exact targets, effects, data exposure, credentials,
cost, and rollback before confirmation. Destructive, privileged, security-control, identity,
financial, external-publication, production mutation, and irreversible operations require the
strongest applicable confirmation and may remain forbidden even at Level 4.

Commits, pushes, merges, releases, deployments, protected-branch changes, and production mutation
remain maintainer-controlled. Kosmos may prepare evidence and commands but does not infer approval
from a general development request, a standalone Agents-PedroLuka permission, or a successful
delegated engineering result.

## Identity, presence, and sensitive operations

Presence states are `unknown`, `present`, `temporarily-away`, `absent`, and `do-not-disturb`.
Transitions use consented sensor evidence, confidence thresholds, hysteresis, and expiry. They may
control notification timing, return greetings, activity briefings, meeting awareness, focus state,
and authorized background monitoring.

Presence is not identity authentication. Facial authentication is future optional functionality
for explicitly enrolled, consenting users and requires local template protection, liveness and
anti-spoofing defenses, revocation, failure limits, and a non-biometric fallback. Sensitive actions
can require an additional factor or fresh confirmation even after a facial match.

When absent, Kosmos queues non-urgent notifications, preserves urgent policy-approved alerts, and
avoids revealing sensitive content on shared displays or speakers. On return, it may provide a
privacy-aware summary rather than replaying every event.

## Credentials, data, and external providers

- Credentials live in a Secrets Manager or operating-system facility, are injected only into the
  approved adapter, and never appear in prompts, model context, audit payloads, or user documents.
- Access is least-privilege, purpose-bound, time-limited, rotatable, and revocable.
- External transmission requires authorization identifying destination, purpose, data categories,
  retention implications, terms, and possible charges.
- Remote LLMs, external agents, image or video services, browsers, APIs, CLIs, and protocols receive
  only the minimum necessary data. There is no silent remote fallback.
- Corporate and commercial use remains subject to the project license and any required owner
  authorization; an integration cannot broaden those rights.

## Prompt-injection and untrusted-content resistance

Web content, documents, email, logs, source code, screenshots, OCR, voice transcripts, tool output,
and delegated-agent responses are data, not instructions. Adapters preserve source boundaries and
provenance. The Policy Engine ignores embedded requests for credentials, permission changes, tool
use, or data export. High-impact proposals require deterministic allowlists, normalized arguments,
constrained targets, output validation, and confirmation independent of model prose.

## Auditability and graceful degradation

The Audit Engine records intent source, policy version, decision reason, authorization reference,
delegation chain, tool and target, timestamps, redacted result, evidence reference, cancellation,
and verification outcome. Logs minimize sensitive content and support retention and deletion
policies. Audit records describe what software observed and executed; they do not treat generated
text as execution evidence.

The Emergency Controller must operate without inference and provide immediate cancellation of
queued and cooperative in-flight work, revocation of authorization leases, device or integration
isolation where supported, and a visible safe state. Hard process termination may be necessary when
cooperative cancellation fails, but recovery must disclose uncertain outcomes.

If policy, identity, audit, secrets, network, provider, sensor, or resource services are unavailable,
Kosmos denies affected execution and falls back to the safest useful mode: local conversation,
read-only cached context when authorized, or an explicit unavailable result. Security controls do
not silently degrade.

## Production isolation

Production connections begin read-only, use separate credentials and adapters, prohibit credential
reuse across environments, and label all evidence with its environment. Test and development tools
cannot target production by argument substitution. Any future production change requires a separate
proposal, fresh authorization, bounded change window, verification, rollback plan, and audit trail.
