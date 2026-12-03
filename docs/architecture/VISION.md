# Product Vision

## Status and purpose

This document defines the approved long-term product direction for Kosmos. It is a product vision,
not a statement that future capabilities are implemented. Current evidence is authoritative in
[Implementation Status](IMPLEMENTATION-STATUS.md); delivery sequence and gates remain authoritative
in the [Official Roadmap](ROADMAP.md).

Kosmos is a source-available, local-first personal intelligence system that acts as one coherent
assistant. It is intended to perceive, understand, remember, reason, plan, execute, delegate,
monitor, and anticipate while preserving human authority. Specialized internal responsibilities
must strengthen the single Kosmos identity rather than expose a collection of disconnected bots.

## Product principles

- **Unified identity:** one personality, interaction model, and accountable task owner across
  conversation, voice, desktop, automation, monitoring, and delegated work.
- **Local-first operation:** local inference and deterministic local software remain the default.
  Core usefulness must not require a paid API, subscription, credit balance, or silent external
  fallback.
- **Software-enforced authority:** the AI interprets intent; deterministic software validates
  permissions, arguments, limits, and execution.
- **Selective specialization:** Kosmos routes only the context and tools required for a task. A
  specialized role does not imply a separately loaded model or independent service.
- **Evidence before claims:** observations, recommendations, executed actions, and validated
  outcomes remain distinguishable and auditable.
- **Incremental delivery:** the modular monolith grows through cohesive domain boundaries. New
  services, layers, and frameworks require demonstrated need.
- **Free core:** optional providers and integrations may add value, but loss of an external service
  must not remove local core behavior.
- **Privacy and consent:** external transmission, recording, environmental sensing, identity
  enrollment, and background monitoring require visible, revocable authorization.
- **Accessible continuity:** voice, desktop, and future cross-platform experiences share task state
  without making a conventional chat window the primary product experience.
- **Independent engineering boundary:** Agents-PedroLuka remains useful as a standalone engineering
  team. Kosmos delegates through a supported, versioned contract and does not absorb or duplicate
  its internal coordination, provider integration, or project-specific conventions.

## Product experience

Kosmos should make current activity, ownership, evidence, permissions, and progress legible. The
planned desktop experience retains the approved Control Center, Overlay, and system tray direction,
using PySide6 and Qt Quick subject to technical and licensing validation. The approved procedural
motion system and branding remain unchanged. The interface should support conversation but should
not be redesigned around a conventional chat application.

Presence-aware behavior may defer non-urgent notifications while the user is absent, summarize
relevant activity on return, respect meetings and focus periods, and provide an optional greeting.
Presence is environmental context, never proof of identity. Sensitive actions require the
additional authentication and authorization defined in
[Autonomy and Permissions](AUTONOMY-AND-PERMISSIONS.md).

## Capability domains

The approved future scope spans system and workspace control, developer workflows, monitoring,
memory and knowledge, visual perception, external intelligence, personal organization, smart-home
integration, authenticated remote access, reusable Skills, automation, and cross-platform support.
The complete catalog, dependencies, security constraints, and stage mapping are maintained in the
[Capabilities Roadmap](CAPABILITIES-ROADMAP.md).

The planned Stage 03B prepares the independent
[Agents-PedroLuka](https://github.com/LS-PLuka/Agents-PedroLuka) project for standalone native,
standalone orchestrated, and future Kosmos-delegated development. Stage 04 implements the Kosmos
consumer of that boundary. The contract carries scoped requests, progress, evidence, handoffs, and
artifacts; it does not transfer authority or make either project's internal orchestrator the policy
authority of the other.

Specialized roles operate behind the unified identity as described in the
[Multi-Agent Architecture](MULTI-AGENT-ARCHITECTURE.md). Reusable workflows follow the
[Skills Specification](SKILLS-SPECIFICATION.md). These designs remain subordinate to the central
authorization policy and the [Security and Privacy Principles](SECURITY-AND-PRIVACY.md).

## Boundaries that do not change

- No LLM receives unrestricted operating-system, terminal, infrastructure, or credential access.
- There is no unrestricted autonomy level.
- Production access begins read-only; mutations require explicit authorization and isolation.
- Commits, pushes, merges, deployments, releases, and other maintainer-controlled operations stay
  under maintainer authority.
- External processing is optional, disclosed, purpose-limited, and subject to provider terms,
  privacy, licensing, and cost controls.
- Kosmos does not need local image or video generation models. It may delegate generation through
  supported and authorized services and retrieve the resulting artifacts.
- Corporate and commercial use must comply with PolyForm Noncommercial 1.0.0 and obtain any
  additional authorization required by the project owner.

## Delivery boundary

The maintainer explicitly re-planned the remaining Stage 02.8.B physical validation and deferred
Stage 02.8.C product refinements so intelligence development can proceed. Manual activation and
half-duplex interaction are the initial voice milestone; definitive voice and cadence selection,
the custom wake word, acoustic barge-in, incremental synthesis, complete offline validation, and
final product approval remain unresolved requirements rather than completed gates. Stage 03B is a
planned independent-project phase between Stages 03 and 04, not an implemented Kosmos capability;
Stage 04 remains responsible for the actual Kosmos integration. Stage 02B is the approved next
phase for intelligence harness consolidation and does not implement persistent memory, full RAG,
system control, or a complete multi-agent runtime. Future stages and acceptance gates are defined
in the [official roadmap](ROADMAP.md).
