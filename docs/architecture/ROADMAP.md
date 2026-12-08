# Official Roadmap

Kosmos is delivered incrementally. Implemented software, completed integration, physical
validation, product approval, and future scope are distinct states. Stages 01 and 02 are integrated
into `develop`, but their stated real-world validation remains pending. Stage 02B is the next
approved intelligence-engineering phase. Every Stage 02B–10
capability, including the inserted Stage 03B, is approved product scope and remains unimplemented
unless a later version of this roadmap says otherwise. Sub-stage boundaries and component designs
are provisional implementation decisions.

## Stage 00 — Project Foundation

Complete.

## Stage 01 — Core Engine

- **01.1 — Core Foundation:** complete
- **01.2 — Ollama Provider:** adapter implemented and automatically tested; real inference
  validation on the target Ubuntu host remains pending
- **01.3 — Conversation Engine:** complete and integrated into `develop`
- **01.4 — Personality Engine:** complete and integrated into `develop`; real behavioral
  validation remains pending
- **01.5 — Tool Calling & Tool Registry:** complete and integrated into `develop`; real Qwen
  validation remains pending
- **01.6 — Core Orchestration & Effort Levels:** complete and integrated; real Qwen validation
  remains pending
- **01.7 — Development CLI:** complete and integrated; real Ubuntu and Qwen validation remain
  pending
- **01.8 — Model Benchmark & Validation:** benchmark infrastructure implemented and automatically
  tested; real model and offline validation on the target Ubuntu host remain pending

Core runtime refinement status at integration:

- **R1 — Personality & Communication:** integrated
- **R2 — Institutional Knowledge:** integrated
- **R3 — Conversation & Context:** integrated
- **R4 — Tool Calling & Reasoning:** integrated
- **R5 — Runtime & CLI Refinement:** integrated
- **R6 — Regression & Final Validation:** automated regression review completed and integrated

Stage 01 implementation is integrated. Live runtime, Qwen behavioral, performance, hardware, and
offline validation remain pending and must not be inferred from the automated suite.

## Stage 02 — Voice Engine

- **02.1 — Voice Foundation:** integrated with automated validation; physical Windows and Ubuntu
  audio validation remains pending
- **02.2 — Text-to-Speech:** integrated with automated validation; real Piper/Razo synthesis,
  physical playback, voice quality, and licensing promotion remain pending
- **02.3 — Speech-to-Text:** integrated with automated simulation; real recognition, microphone,
  offline, performance, model-selection, and Ubuntu validation remain pending
- **02.4 — Voice Activity Detection:** integrated with automated simulation; real Silero inference,
  microphone, offline, performance, threshold, and Ubuntu validation remain pending
- **02.5 — Wake Word Detection:** integrated with automated simulation; no trained Kosmos
  classifier exists, and real inference, microphone, offline, performance, threshold, Ubuntu, and
  licensing validation remain pending
- **02.6 — Voice Orchestration:** integrated with automated simulation; integrated physical
  pipeline, real STT/VAD/wake-word, offline, performance, audio routing, and Windows/Ubuntu
  validation remain pending
- **02.7 — Real-Time Voice Interaction:** integrated with automated simulation; physical continuous
  capture, real integrated inference, acoustic behavior, cadence, offline, performance, and
  Windows/Ubuntu validation remain pending
- **02.8 — Voice Benchmark & Validation:** Phase A benchmark infrastructure, objective metrics,
  scenario catalog, privacy-safe reports, CLI, and procedures implemented with automated
  validation and integrated
  - **02.8.A — Benchmark Infrastructure:** integrated
  - **02.8.B — Physical Validation:** explicitly deferred after initial maintainer-observed Ubuntu
    interaction; real component, reproducible physical Ubuntu, acoustic, offline, performance,
    model-selection, and threshold evidence remain pending
  - **02.8.C — Final Refinements:** initial manual-activation, half-duplex milestone closed after
    deterministic personality, endpoint, and evaluation-tooling refinements; definitive voice and
    cadence selection, custom wake word, acoustic barge-in, incremental synthesis, complete
    physical validation, and final product-experience approval are explicitly deferred

Stage 02.1 provides backend-independent PCM models and ports, bounded capture and playback,
SoundDevice/PortAudio discovery, optional installation, and explicit diagnostics. Stage 02.2 adds
backend-independent synthesis contracts, deterministic text preparation, a bounded adapter for an
independently installed Piper process, and explicit TTS diagnostics. Stage 02.3 adds bounded local
Faster Whisper recognition, immutable results, and explicit diagnostics. Stage 02.4 adds independent
Silero ONNX inference contracts, lossless framing, deterministic segmentation, and VAD diagnostics.
Stage 02.5 adds an independent openWakeWord-compatible ONNX pipeline, lossless 80 ms framing,
deterministic activation policy, and diagnostics. Stage 02.6 adds bounded manual coordination with
Core, structured partial results, cooperative cancellation, conservative playback gain, optional
explicit mono-to-stereo conversion, and integrated diagnostics. It does not implement real-time
interaction.
SoundDevice is incorporated only in the optional `voice` extra. Piper and Razo are not distributed;
Razo remains provisional because provenance, rights, real synthesis, and voice quality are not yet
fully validated. Faster Whisper and ONNX Runtime are optional and model files are external. The
openWakeWord 0.6.0 package is not installed because its Linux TFLite dependency is incompatible
with Python 3.12; Kosmos uses a minimal direct ONNX adapter based on its pinned pipeline revision.

The maintainer explicitly re-planned the outstanding Stage 02.8.B and 02.8.C physical and product
gates so intelligence development can proceed with manual activation and half-duplex interaction as
the initial voice scope. The deferred work remains a gate for full Stage 02 physical, acoustic,
offline, and product approval and must not be described as validated. See the
[Voice Foundation Closure](../development/voice-foundation-closure.md).

## Stage 02B — Intelligence Engineering & Harness Consolidation

**Status:** implementation for 02B.1–02B.7 is present and automatically validated; the 02B.8
architecture review is recorded in the development closure report. Maintainer milestone acceptance
and Ubuntu live-model, target-resource, offline, and subjective evidence remain pending. Baseline
evaluation continues after every material harness change.

**Objective:** evolve the existing Core Orchestrator into a measurable, provider-independent agent
harness that combines task-specific context, structured inference, reliable tool use, bounded
effort strategies, failure recovery, and privacy-preserving evidence without introducing a second
orchestrator or a general multi-agent runtime.

**Dependencies:** integrated Stage 01 Core contracts and benchmark infrastructure; the re-planned
Stage 02 voice boundary; current provider, conversation, registry, executor, effort, cancellation,
and metrics contracts; the [Intelligence Architecture](INTELLIGENCE-ARCHITECTURE.md),
[Context Engineering](CONTEXT-ENGINEERING.md), and
[Evaluation and Observability](EVALUATION-AND-OBSERVABILITY.md) specifications.

**Boundaries:** preserve the modular monolith, `LLMProvider` independence, existing registry and
executor, functional effort defaults, local-first operation, and deterministic authorization and
execution. Stage 02B does not implement persistent memory, full RAG, a complete multi-agent
runtime, general system control, unrestricted planning, or a general workflow engine. It does not
close outstanding Core real-model or Voice physical and acoustic validation.

**Sub-stages and deliverables:**

- **02B.1 — AI Architecture Audit & Baseline:** inventory current prompts, context, routes,
  inference/tool loops, limits, metrics, failure states, model configuration, and test evidence;
  establish versioned PT-BR model-only and existing-harness baselines without changing defaults.
- **02B.2 — Context Engineering:** construct task-specific, trust-labeled context; separate
  conversational and internal inference prompts; introduce measured token-aware planning and
  response reservation where supported; evaluate deterministic compaction and optional bounded
  summarization without persistent memory.
- **02B.3 — Structured Outputs & Intent Routing:** add optional provider-independent structured
  inference contracts, schema validation, ambiguity handling, bounded correction, and deterministic
  routing for unambiguous supported operations.
- **02B.4 — Tool Selection & Execution Reliability:** add domain discovery and relevant filtering,
  preserve authorization intersection, improve argument and result evidence, and define bounded
  correction, idempotency, replay, and uncertain-outcome behavior for each applicable tool class.
- **02B.5 — Effort Policies & Inference Strategies:** evaluate context, thinking, planning,
  retrieval readiness, inference count, tool, time, response, and verification strategies without
  changing permission or enabling reserved levels without evidence.
- **02B.6 — Observability & Failure Recovery:** add privacy-preserving structured traces, explicit
  stop reasons, cancellation evidence, resource budgets, bounded retry or correction where safe,
  and controlled partial and uncertain outcomes.
- **02B.7 — Evals & Comparative Benchmarks:** maintain versioned PT-BR behavioral and task-success
  datasets; compare model-only, existing harness, improved context/routing, and applicable
  ablations; record accuracy, policy, latency, throughput, resource, and inference metrics.
- **02B.8 — Intelligence Architecture Validation:** run applicable automated, adversarial,
  real-Qwen, target-hardware, offline, performance, and manual personality evaluation; reconcile
  documentation and obtain maintainer acceptance without promoting missing evidence.

**Acceptance criteria:** the baseline and final reports identify software, model, artifact,
quantization, context, dataset, provider, environment, evidence mode, and cold/warm state; routes,
schemas, tool proposals, executed effects, authorization, and terminal states remain distinct;
context construction preserves trust and required active data; every loop has inference, tool,
time, context, resource, and cancellation bounds; model, retrieved, tool, and external content
cannot grant authority; effort changes never expand permission; deterministic graders and real
execution evidence cover applicable objective behavior; subjective PT-BR personality remains
manually reviewed; target-hardware and offline claims have reproducible evidence; failures and
limitations are visible; and no Stage 03, 03B, 04, or 05 capability is implied.

**Explicit deferrals:** durable memory, embeddings, document ingestion, vector storage, RAG,
general specialized-agent execution, broad MCP integration, workflow engines, autonomous system
control, and unresolved Voice physical/acoustic work remain in their assigned stages. SQLite,
FTS5, exact vector search, `sqlite-vec`, embedding models, and any additional provider capability
remain candidates until separately evaluated and approved.

## Cross-cutting delivery rules for Stages 02B–10

Every stage must preserve the modular monolith, add dependencies only for a current need after
licensing review, keep external processing optional and explicit, expose cancellation and audit
evidence proportionate to risk, and distinguish automated, simulated, physical, offline, security,
and product validation. A cross-cutting foundation may be introduced earlier only when its current
stage requires it; that does not make later capabilities available.

## Stage 03 — System Control and Permission Foundations

**Objective:** establish deterministic authorization and safe local control before adding agents or
automation.

**Main deliverables:** Policy Engine foundation; risk and permission model; authorization leases;
Audit Engine; Secrets Manager boundary; Emergency Controller; Task Manager and Project Registry
foundations; constrained OS, application, file, process, resource, diagnostics, and workspace
adapters.

**Dependencies:** completed or explicitly re-planned Stage 02.8.B and 02.8.C; accepted Stage 02B
intelligence boundaries; existing Core tool and orchestration boundaries; Security and Privacy
Principles.

**Security requirements:** deny by default; least privilege; exact target and environment scoping;
separation of intent, authentication, authorization, and execution; reversible operations where
possible; sensitive confirmation; prompt-injection resistance; credential isolation; independent
emergency cancellation; no unrestricted execution.

**Sub-stages:** 03.1 permission and risk contracts (implementation prepared for architect and
maintainer review; no system-control capability enabled); 03.2 audit, secrets, and emergency
foundations; 03.3 Project Registry and Task Manager; 03.4 read-only system diagnostics; 03.5 bounded
state-changing control with approvals; 03.6 security, failure, and physical validation.

**Acceptance criteria:** deterministic policy tests cover capability, tool, environment, risk, and
expiry; adapters cannot bypass policy or audit; destructive and privileged actions are denied or
freshly confirmed; emergency stop works without inference; credentials and sensitive arguments are
redacted; Windows development tests and primary Ubuntu physical validation pass; documentation
does not imply general autonomy.

## Stage 03B — Engineering Team Foundation & Integration Readiness

**Status:** planned for the independent
[Agents-PedroLuka](https://github.com/LS-PLuka/Agents-PedroLuka) project; not implemented,
validated, distributed, or released by this roadmap change. This phase is inserted between Stages
03 and 04 without renumbering existing stages and without modifying Agents-PedroLuka in this
documentation change.

**Objective:** make Agents-PedroLuka a dependable, independently usable engineering team for
everyday software development while exposing a supported integration boundary that Kosmos can
consume in Stage 04.

**Operating modes:** standalone native operation through supported Codex and Claude Code surfaces;
standalone orchestrated operation through Agents-PedroLuka coordination; and Kosmos-delegated
operation through the versioned programmatic contract. The same project conventions, safety
constraints, quality evidence, and maintainer authority apply in every mode.

**Main deliverables:** an evidence-based implementation audit; consolidated agents, engineering
standards, and skills; bounded context and project-discovery behavior; coordination, delegation, and
structured handoffs; isolation and permission controls; real quality gates and safe artifact
integration; native Codex and Claude Code support; a versioned programmatic integration contract;
repeatable benchmarks and real-project validation; and complete documentation, licensing,
distribution, and stable-release evidence.

**Dependencies:** the independent Agents-PedroLuka repository and its verified current behavior;
relevant Stage 03 policy, audit, task, project, constrained-execution, and emergency contracts for
the future Kosmos-delegated mode; supported Codex and Claude Code interfaces; and maintainer review
of licensing, distribution, security, and compatibility decisions. Standalone usefulness must not
depend on Kosmos or on a paid or silently selected external provider.

**Security and governance requirements:** preserve repository-specific conventions; treat repository
content and agent output as untrusted data; isolate projects, workspaces, credentials, and provider
contexts; bound tools, commands, resources, concurrency, time, and data scope; disclose every
external recipient and transmitted data; keep external providers optional; validate handoffs and
artifacts before integration; preserve cancellation and audit evidence; and reserve commits, pushes,
merges, releases, deployments, protected-history changes, and production mutations for the
maintainer. Agents-PedroLuka may coordinate its own standalone workflows, but it cannot become a
second Kosmos orchestration, authorization, policy, audit, or emergency-control authority.

**Proposed sub-stages:**

- **03B.1 — Existing implementation audit:** inventory architecture, agents, prompts, standards,
  skills, tools, workflows, tests, integrations, distribution, licenses, and known gaps against
  observed behavior rather than documentation claims.
- **03B.2 — Agent, standards and skill consolidation:** remove conflicting or duplicated guidance,
  define cohesive responsibilities and precedence, preserve project conventions, and version the
  supported engineering profiles and skills.
- **03B.3 — Context engine and project discovery:** discover repository structure, instructions,
  history, tooling, and relevant context with provenance, freshness, ignore rules, isolation, and
  measurable context and token budgets.
- **03B.4 — Coordination, delegation and structured handoffs:** define accountable ownership,
  bounded delegation, task state, cancellation, partial failure, evidence, and machine-readable
  handoffs without depending on Kosmos orchestration.
- **03B.5 — Isolation, permissions and security:** enforce least privilege, workspace and provider
  isolation, allowlisted execution, secret exclusion, prompt-injection resistance, external-data
  disclosure, time and resource limits, and fail-closed behavior.
- **03B.6 — Real quality gates and safe artifact integration:** execute actual project-defined
  format, lint, type, test, build, and security gates where applicable; distinguish unavailable,
  skipped, failed, and passed checks; verify provenance and scope before applying generated
  artifacts; and prohibit fabricated validation.
- **03B.7 — Native Codex and Claude Code integration:** support their documented native extension
  and execution mechanisms while keeping provider selection explicit, replaceable, scoped, and
  compatible with standalone use.
- **03B.8 — Versioned programmatic integration contract:** publish a backward-compatible contract
  for capabilities, task requests, context manifests, permission requirements, progress,
  cancellation, structured handoffs, artifacts, evidence, errors, version negotiation, and
  compatibility; it transports intent and evidence but never grants authority.
- **03B.9 — Benchmarks and real-project validation:** measure completion quality, convention
  adherence, defect detection, quality-gate accuracy, handoff integrity, isolation, cancellation,
  latency, resource use, and token efficiency across representative real repositories and all three
  operating modes, with reproducible baselines and explicit limitations.
- **03B.10 — Documentation, licensing, distribution and stable release:** complete user, operator,
  contributor, security, integration, migration, and troubleshooting documentation; verify direct
  and relevant transitive licenses and provider terms; produce reproducible distribution and
  upgrade paths; and release only after the maintainer approves the accumulated evidence.

**Acceptance criteria:** Agents-PedroLuka remains useful without Kosmos in both native and
orchestrated modes; supported Codex and Claude Code paths pass their declared compatibility tests;
the versioned contract supports a simulated Kosmos consumer without implementing Stage 04; project
conventions and permission boundaries survive discovery, delegation, and handoff; quality gates run
real commands and report exact evidence; artifact integration is scoped, reviewable, and reversible;
benchmarks demonstrate measured token efficiency and real-project outcomes without hiding failures;
external disclosure and provider selection are explicit; maintainer Git and deployment authority is
preserved; and documentation, licensing, packaging, security, upgrade, and rollback evidence is
approved before a stable release.

## Stage 04 — Developer Agent

**Objective:** implement the Kosmos Developer Agent by consuming the supported Stage 03B contract
within Kosmos policy, task, audit, and maintainer boundaries.

**Main deliverables:** Kosmos-side Developer Agent responsibility profile; adapter and version
negotiation for the Stage 03B programmatic contract; mapping between Kosmos tasks, authorization
leases, cancellation, audit evidence, handoffs, and artifacts; project-aware engineering workflows;
and user-visible delegated progress and degraded states. Stage 04 reuses Stage 03B engineering-team
capabilities instead of recreating its agent coordination, project discovery, quality gates, native
provider integrations, or permission model.

**Dependencies:** Stage 03 policy, tasks, projects, audit, secrets, constrained processes, and
emergency controls; a maintainer-approved Stage 03B stable contract and compatibility evidence.

**Security requirements:** repository and command allowlists; sandbox and timeout boundaries;
untrusted repository-instruction handling; explicit external data disclosure; result verification;
no autonomous commits, pushes, merges, deployments, or protected-history changes.

**Proposed sub-stages:** 04.1 contract adapter and capability negotiation; 04.2 Kosmos task,
permission, context, and audit mapping; 04.3 delegated workflow, progress, cancellation, and
artifact integration; 04.4 user-visible disclosure and degraded operation; 04.5 adversarial,
compatibility, and real-project validation.

**Acceptance criteria:** Kosmos can negotiate a supported Stage 03B contract version, explain
project evidence, and run an approved bounded workflow without bypassing either system's safety
controls; delegation names recipient, data, scope, time, and cost boundary; external results are
validated and audited; cancellation and partial failure are visible; incompatible versions fail
safely; no duplicate orchestration or policy authority is introduced; and maintainer Git and
deployment authority is preserved.

## Stage 05 — Memory, Knowledge, and Project Context

**Objective:** add durable, user-controlled memory and evidence-based retrieval without confusing
stored data with identity, authorization, or truth.

**Main deliverables:** working, semantic, episodic, and procedural memory categories backed by
shared infrastructure where appropriate; persistent conversational memory; Personal Knowledge
Base; authorized document ingestion; semantic retrieval and RAG; project-specific context;
historical incident schema; context-aware recommendations; provenance, fact/inference distinction,
conflict and freshness handling, inspection, correction, export, retention, and deletion controls.

**Dependencies:** Stage 03 identity, policy, audit, secrets, projects, and tasks; Stage 04 project
model for engineering context.

**Security requirements:** authorized ingestion and access filtering before retrieval; encryption
and local storage by default; purpose and project isolation; data minimization; source provenance,
freshness, conflicts, and fact/inference labels; memory-poisoning and prompt-injection defenses;
retention and sensitive-data controls; user inspection, correction, export, and deletion; no
memory-derived permission.

**Proposed sub-stages:** 05.1 storage and lifecycle policy; 05.2 explicit conversational memory;
05.3 authorized extraction, normalization, chunking, documents, and knowledge base; 05.4 text,
vector, optional hybrid retrieval, reranking, and grounded generation; 05.5 project and incident
context; 05.6 privacy, poisoning, retrieval quality, migration, deletion, reindexing, resource
contention, and offline validation.

**Acceptance criteria:** retrieval cannot cross access scope; every surfaced memory has provenance;
users can inspect, correct, export, and delete eligible data; injection tests cannot convert content
into authority; recommendations identify evidence and uncertainty; offline local operation passes.

## Stage 06 — Proactive Intelligence and Monitoring

**Objective:** turn authorized events into useful observation, recommendations, schedules, and
routines without granting events execution authority.

**Main deliverables:** typed in-process Event Bus; Task Scheduler; monitoring adapters and Sentinel
role; daily briefing; notification intelligence; security, backup, dependency, production, and
development monitoring; Docker, Kubernetes, AWS, PostgreSQL, RabbitMQ, logs, REST metrics, Spring
Boot Actuator, and CI/CD evidence; incident investigation; calendar, reminders, meeting-assistant
foundation; Focus and Gaming modes.

**Dependencies:** Stage 03 policy/tasks/audit/emergency; Stage 04 engineering investigation; Stage
05 historical and project context. Provider-specific remote adapters may wait for Stage 08.

**Security requirements:** production starts read-only with isolated credentials; event provenance,
deduplication, and rate limits; no event-based authorization; recording and participant consent;
log redaction and injection resistance; reversible modes; explicit notification privacy.

**Proposed sub-stages:** 06.1 events and scheduling; 06.2 local and development monitoring; 06.3
production read-only adapters; 06.4 investigation and historical correlation; 06.5 briefings,
notifications, calendar, and routines; 06.6 reliability, load, security, and operational validation.

**Acceptance criteria:** missed, duplicate, delayed, and malicious events behave deterministically;
production credentials cannot mutate state; alerts link to evidence and separate fact from
inference; schedules retain explicit authorization and timezone behavior; outages yield bounded
partial results; representative monitoring is validated without exposing secrets.

## Stage 07 — Desktop Experience

**Objective:** make Kosmos's unified identity, state, tasks, evidence, permissions, and emergency
controls continuously understandable without centering a conventional chat UI.

**Main deliverables:** PySide6 and Qt Quick Control Center, Overlay, and system tray; task and agent
activity; permission and delegation surfaces; progress, evidence, and degraded-state visibility;
approved procedural motion and branding; accessible interaction and localization foundations.

**Dependencies:** stable Stage 03 task, policy, audit, and emergency contracts; Stage 06 activity and
notification semantics; approved branding artifacts and licensing review.

**Security requirements:** accurate permission summaries; authentication for sensitive settings;
privacy-safe lock-screen, shared-display, and absence behavior; no visual element grants authority;
emergency controls remain accessible; sensitive content is redacted by context.

**Proposed sub-stages:** 07.1 desktop shell and state model; 07.2 Control Center; 07.3 Overlay and
tray; 07.4 permissions, tasks, and evidence; 07.5 approved motion integration; 07.6 accessibility,
performance, packaging, licensing, and physical validation.

**Acceptance criteria:** visual state matches authoritative runtime state; approvals show exact
effects; cancellation is reachable; approved asset hashes and behavior remain unchanged; the UI is
usable with keyboard and accessibility support; target Ubuntu rendering and resource use are
measured; no primary conventional chat redesign is introduced.

## Stage 08 — Web Intelligence and External Integrations

**Objective:** add grounded web research and optional external providers through transparent,
replaceable, policy-controlled adapters.

**Main deliverables:** Researcher and Coordinator roles; web search, fetch, extract, and research;
source evaluation and citations; optional remote LLMs; external AI and image/video delegation;
artifact retrieval; supported API, CLI, protocol, and browser adapters; GitHub, Azure DevOps, AWS,
calendar, CI/CD, and other approved provider integrations.

**Dependencies:** Stage 03 policy/audit/secrets; Stage 04 delegation patterns; Stage 05 provenance
and retrieval; Stage 06 integration consumers; Stage 07 disclosure and permission surfaces.

**Security requirements:** explicit destination and data authorization; no silent fallback;
provider terms, retention, licensing, and cost controls; scoped credentials; malicious-content and
prompt-injection isolation; browser sandboxing; artifact validation; local core remains useful when
offline.

**Proposed sub-stages:** 08.1 external adapter and disclosure contract; 08.2 web retrieval and source
evaluation; 08.3 remote inference and agent delegation; 08.4 artifact and media delegation; 08.5
developer, infrastructure, and personal integrations; 08.6 privacy, cost, offline, and adversarial
validation.

**Acceptance criteria:** every external request identifies destination and disclosed data; citations
remain traceable; injected content cannot request tools or secrets; quotas and failures degrade
cleanly; artifacts retain provenance; no paid service is required for core behavior; terms and
licenses are recorded before incorporation.

## Stage 09 — Multimodal Intelligence, Perception, and Authentication

**Objective:** add consented visual and environmental context plus optional strong authentication
without treating observation as identity or authority.

**Main deliverables:** Observer role; screen and screenshot awareness; OCR and accessibility
context; camera environmental awareness; object and gesture recognition; Presence Engine and
absence-aware behavior; facial enrollment and authentication; liveness and anti-spoofing; optional
additional authentication for sensitive operations.

**Dependencies:** Stage 03 identity/policy/audit/emergency; Stage 05 data lifecycle; Stage 06 events
and notifications; Stage 07 indicators and privacy UI; Stage 08 only for explicitly authorized
remote perception.

**Security requirements:** visible and revocable sensing consent; local processing by default;
camera and screen minimization; retention disabled by default; app/region exclusions; protected
biometric templates; liveness testing; failure limits and non-biometric fallback; fresh policy
evaluation for every sensitive operation.

**Proposed sub-stages:** 09.1 consent and capture boundaries; 09.2 screen, accessibility, and OCR;
09.3 environmental objects and gestures; 09.4 presence states and notification behavior; 09.5
facial authentication and liveness; 09.6 privacy, spoofing, bias, hardware, and physical validation.

**Acceptance criteria:** sensing state is always visible; presence expires and never authenticates;
absence behavior protects sensitive content; biometric enrollment, revocation, fallback, and
anti-spoofing meet the approved threat model; remote transmission is separately authorized;
physical validation covers representative lighting, devices, attacks, and failure modes.

## Stage 10 — Skills, Ecosystem, and Cross-platform Expansion

**Objective:** let users compose portable, reusable, authorized workflows and extend Kosmos without
weakening central policy or local-first operation.

**Main deliverables:** Skill Registry and declarative Skills; Workflow Engine; repeated-workflow
suggestions; Home Assistant; authenticated remote access; custom integrations; mature task
scheduling; OS adapters and packaging for approved platforms.

**Dependencies:** stable contracts from Stages 03–09, especially policy, tasks, audit, secrets,
events, UI permissions, integrations, and perception consent.

**Security requirements:** signed or provenance-tracked Skill sources; schema and operation
validation; step-level authorization; registration and permission approval; bounded timeouts,
resources, retries, and compensation; encrypted remote access; smart-home safety; platform-specific
permission review; emergency cancellation across workflows.

**Proposed sub-stages:** 10.1 Skill schema and registry; 10.2 workflow execution and failure handling;
10.3 suggestions and lifecycle; 10.4 Home Assistant and approved ecosystem adapters; 10.5
authenticated remote access; 10.6 cross-platform parity, packaging, migration, and security
validation.

**Acceptance criteria:** a Skill cannot override policy; version or permission expansion requires
approval; representative Skills execute with deterministic failure and audit behavior; remote and
smart-home operations are scoped and revocable; supported-platform claims have physical evidence;
local core functionality remains available without external subscriptions.

## Traceability and related specifications

The [Capabilities Roadmap](CAPABILITIES-ROADMAP.md) maps every approved capability to its purpose,
dependencies, security considerations, and proposed stage. The [Product Vision](VISION.md),
[Implementation Status](IMPLEMENTATION-STATUS.md),
[Intelligence Architecture](INTELLIGENCE-ARCHITECTURE.md),
[Context Engineering](CONTEXT-ENGINEERING.md),
[Memory and Knowledge Architecture](MEMORY-AND-KNOWLEDGE.md),
[Evaluation and Observability](EVALUATION-AND-OBSERVABILITY.md),
[Multi-Agent Architecture](MULTI-AGENT-ARCHITECTURE.md),
[Autonomy and Permissions](AUTONOMY-AND-PERMISSIONS.md), and
[Skills Specification](SKILLS-SPECIFICATION.md) define complementary product and architectural
boundaries and do not alter current implementation status. Significant cross-cutting rationale is
recorded in the [Architecture Decision Records](decisions/README.md).
