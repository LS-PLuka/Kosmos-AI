# Architecture Overview

Kosmos starts as a modular monolith organized by business capability. This choice keeps deployment,
local operation, refactoring, and cross-module transactions simple while preserving explicit
boundaries. It is not a temporary microservice decomposition.

## Dependency direction

Business behavior must not depend directly on graphical frameworks or external providers. The
desktop layer presents state and user intent; it does not execute tools or decide authorization.
The Core Engine must remain usable without a GUI. System and service integrations should be kept at
the edge and introduced behind adapters when a concrete testing, replacement, or security need
exists.

Kosmos is a hybrid, local-first orchestration system. The local model interprets intent and
coordinates conversation, but software owns validation, authorization, deterministic operations,
and execution. External intelligence is optional and must never become a hidden runtime
requirement. The detailed decisions are in the
[Intelligence Architecture](INTELLIGENCE-ARCHITECTURE.md).

The future product direction is consolidated in the [Product Vision](VISION.md). The
[Multi-Agent Architecture](MULTI-AGENT-ARCHITECTURE.md),
[Autonomy and Permissions](AUTONOMY-AND-PERMISSIONS.md),
[Capabilities Roadmap](CAPABILITIES-ROADMAP.md), and
[Skills Specification](SKILLS-SPECIFICATION.md) describe approved future scope and provisional
design decisions. They do not make those capabilities available.

The [Implementation Status](IMPLEMENTATION-STATUS.md) is the canonical current-evidence summary.
The [Official Roadmap](ROADMAP.md) is canonical for sequence and acceptance gates. The repository
[Documentation Map](../README.md) defines the remaining ownership boundaries.

Modules may later use `domain`, `application`, `infrastructure`, and `presentation` subdirectories,
but only after implemented behavior demonstrates the need. Empty architectural layers are avoided.

## Module status

| Module | Responsibility and current status |
| --- | --- |
| `core` | Foundations and Stage 01.6 bounded orchestration are integrated |
| `intelligence` | Text inference, Ollama, conversation, personality, institutional knowledge, and Stage 01.5 tool calling are integrated; real model behavior remains pending |
| `benchmarking` | Stage 01.8 Core and Stage 02.8 voice scenario, metric, runner, and reporting infrastructure is implemented; real validation remains pending |
| `cli` | Development-only runtime composition and terminal presentation are implemented |
| `voice` | Stages 02.1–02.7 PCM through real-time interaction are implemented with automated simulation; real integrated voice validation remains pending |
| `system` | Operating system, applications, files, and processes |
| `developer` | Development agents, projects, sessions, and tasks |
| `memory` | Context, persistent memory, and information retrieval |
| `monitoring` | Infrastructure, service, and resource monitoring |
| `automation` | Scheduling, events, routines, and proactive actions |
| `integrations` | External service integrations |
| `security` | Authorization, permissions, and execution policies |
| `desktop` | Control Center, Overlay, tray, and visual engine |
| `vision` | Computer vision and multimodal processing |
| `plugins` | Kosmos extension mechanisms |

The remaining business-capability entries describe planned boundaries only. `cli` and
`benchmarking` are implemented support packages rather than future business domains. See the
[Core Foundation specification](core-foundation.md) and
[Voice Foundation specification](voice-foundation.md) and
[Text-to-Speech specification](text-to-speech.md), and
[Speech-to-Text specification](speech-to-text.md), and
[Voice Activity Detection specification](voice-activity-detection.md), and
[Wake Word Detection specification](wake-word-detection.md) for implemented behavior.
The [Real-Time Voice Interaction specification](real-time-voice-interaction.md) defines continuous
capture ownership, activation, endpointing, follow-up, interruption, and duplex limits.
The [Voice Product Specification](voice-specification.md) preserves provider-independent acoustic
requirements and documents the current Piper mapping without inventing unsupported controls.

## Architectural rules

- Prefer high cohesion and low coupling; avoid circular dependencies.
- Keep framework code at boundaries and business rules independently testable.
- Separate intent, authorization, and execution for every sensitive tool action.
- Make external providers replaceable where the product requires choice or offline operation.
- Use synchronous or asynchronous execution according to measured needs, not fashion.
- Record significant cross-cutting decisions as architecture decision records when they arise.
- Prefer deterministic software over LLM output for exact calculations, counts, state checks,
  validation, authorization, and execution.
- Deny unauthorized operations by default and prohibit unrestricted terminal access by an LLM.

## Implemented dependency boundary

The `intelligence` models represent Kosmos concepts and do not expose an Ollama or HTTP schema.
Application code depends on the asynchronous `LLMProvider` protocol for complete and streaming
inference. `OllamaProvider` is an edge adapter that depends inward on this port and the models.
Tests and future integrations can substitute implementations without changing the domain boundary.

## Architectural references

- [Implementation Status](IMPLEMENTATION-STATUS.md): canonical implemented, validated, reported,
  pending, planned, and deferred states
- [Product Vision](VISION.md): approved long-term identity, experience, principles, and boundaries
- [Context Engineering](CONTEXT-ENGINEERING.md): task-specific context, trust, budgets, compaction,
  and future retrieval input
- [Memory and Knowledge Architecture](MEMORY-AND-KNOWLEDGE.md): Stage 05 memory categories,
  lifecycle, RAG pipeline, and candidate technologies
- [Evaluation and Observability](EVALUATION-AND-OBSERVABILITY.md): separate evaluation categories,
  datasets, comparative experiments, metrics, and structured traces
- [MCP Interoperability](MCP-INTEROPERABILITY.md): optional protocol adapter and native policy
  boundaries
- [Multi-Agent Architecture](MULTI-AGENT-ARCHITECTURE.md): future unified specialized roles,
  supervision, resources, and collaborative workflows
- [Autonomy and Permissions](AUTONOMY-AND-PERMISSIONS.md): future deterministic authorization,
  autonomy levels, identity, audit, and emergency controls
- [Capabilities Roadmap](CAPABILITIES-ROADMAP.md): capability-purpose-dependency-security-stage
  traceability matrix
- [Skills Specification](SKILLS-SPECIFICATION.md): future declarative authorized workflows
- [Core Foundation](core-foundation.md): implemented Stage 01.1 behavior
- [Ollama Provider](ollama-provider.md): implemented Stage 01.2 adapter and pending real validation
- [Conversation Engine](conversation-engine.md): implemented Stage 01.3 in-memory conversation
  management
- [Personality Specification](PERSONALITY-SPECIFICATION.md): official Kosmos behavioral and
  future voice identity
- [Personality Engine](personality-engine.md): implemented Stage 01.4 personality representation
  pending real behavioral validation
- [Institutional Knowledge](institutional-knowledge.md): trusted product facts, capability states,
  roadmap boundary, and system-instruction composition
- [Tool Calling and Tool Registry](tool-calling.md): Stage 01.5 contracts, validation,
  authorization, execution, pure tools, and native Ollama integration
- [Stage 03.1 Permission Contracts](tool-calling.md#stage-031-permission-contracts): typed
  permission, scope, lease, and policy foundation with current PURE-only execution
- [Voice Foundation](voice-foundation.md): Stage 02.1 PCM contracts, optional SoundDevice adapter,
  explicit diagnostics, and pending physical validation
- [Text-to-Speech](text-to-speech.md): Stage 02.2 contracts, deterministic text preparation,
  external Piper adapter, diagnostics, licensing review, and pending real validation
- [Speech-to-Text](speech-to-text.md): Stage 02.3 local model validation, Faster Whisper adapter,
  bounded PCM recognition, diagnostics, concurrency, and pending real validation
- [Voice Activity Detection](voice-activity-detection.md): Stage 02.4 Silero ONNX adapter, framing,
  deterministic segmentation, diagnostics, and pending real validation
- [Wake Word Detection](wake-word-detection.md): Stage 02.5 direct ONNX pipeline, deterministic
  activation policy, diagnostics, and pending custom model and real validation
- [Voice Orchestration](voice-orchestration.md): Stage 02.6 bounded voice/Core coordination,
  transaction boundaries, output policy, diagnostics, and pending physical validation
- [Real-Time Voice Interaction](real-time-voice-interaction.md): Stage 02.7 continuous capture,
  framing, activation handoff, endpointing, follow-up, and conservative half-duplex policy
- [Voice Product Specification](voice-specification.md): Stage 02.8 product voice, cadence,
  provider capability, and pending approval boundaries
- [Core Orchestration](core-orchestration.md): Stage 01.6 coordination, limits, context, and metrics
- [Development CLI](../development/development-cli.md): Stage 01.7 terminal composition and usage
- [Model Benchmark and Validation](../development/model-benchmark.md): Stage 01.8 suites, evidence,
  metrics, and reporting
- [Voice Benchmark and Validation](../development/voice-benchmark.md): Stage 02.8 modes, suites,
  objective metrics, reports, and evidence boundaries
- [Voice Foundation Closure](../development/voice-foundation-closure.md): initial manual and
  half-duplex scope, Stage 02.8.C status, explicit deferrals, and validation resume gate
- [Ubuntu Core Engine Validation](../development/ubuntu-validation.md): maintainer-run validation
  and promotion checklist
- [Effort Levels](effort-levels.md): supported and reserved Kosmos effort policies
- [Intelligence Architecture](INTELLIGENCE-ARCHITECTURE.md): hybrid intelligence, providers,
  effort levels, and planned web research
- [Security and Privacy Principles](SECURITY-AND-PRIVACY.md): trust and authorization constraints
- [Official Roadmap](ROADMAP.md): incremental delivery stages, dependencies, and acceptance gates
- [Architecture Decision Records](decisions/README.md): accepted cross-cutting rationale and open
  technology selections
