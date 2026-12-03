# Capabilities Roadmap

## Reading this catalog

This document maps every approved capability to a proposed delivery stage. Approval of product
scope does not mean that a capability is implemented, available, validated, or authorized. Stage
placement and component boundaries are provisional implementation decisions and may be refined by
maintainer review without removing approved scope.

Common dependencies are abbreviated below: **H2B** is the Stage 02B intelligence harness; **S3** is
the Stage 03 policy, audit, task, emergency, and constrained-execution foundation; **E3B** is the
independent Agents-PedroLuka engineering-team
and versioned-contract foundation; **M5** is Stage 05 access-scoped memory and retrieval; **E6** is
the Stage 06 event and scheduling foundation; **D7** is the Stage 07 desktop permission and activity
experience; **X8** is the Stage 08 external-integration boundary; and **V9** is the Stage 09
consented perception boundary. All capabilities also depend on the central authorization model in
[Autonomy and Permissions](AUTONOMY-AND-PERMISSIONS.md).

## Intelligence engineering

| Capability | Purpose | Principal dependencies | Security considerations | Stage |
| --- | --- | --- | --- | --- |
| Bounded agent harness | Evolve Core orchestration for multi-step tasks and controlled failure recovery | Existing Core orchestrator | Fixed budgets, cancellation, no competing policy authority | 02B |
| Task-specific context | Select minimum relevant trusted and untrusted context | Conversation and orchestration context | Trust labels, minimization, no context-derived permission | 02B |
| Structured inference and routing | Validate optional model structures and avoid unnecessary inference | Provider-independent capability | Schema validity is not truth or authorization | 02B |
| Reliable tool selection | Discover and filter relevant native tools before authorization intersection | Registry, executor, provider capability | Real execution evidence, argument validation, replay policy | 02B |
| Behavioral and task evals | Measure model and harness behavior separately from software tests | Existing benchmarking | Versioned PT-BR data, privacy-safe reports, no mandatory paid judge | 02B |

## System and workspace

| Capability | Purpose | Principal dependencies | Security considerations | Stage |
| --- | --- | --- | --- | --- |
| Operating-system and application control | Perform bounded user-authorized desktop operations | S3; OS adapters | Allowlisted operations, exact targets, preview, cancellation | 03 |
| File and process management | Inspect and manage scoped files and processes | S3 | Path/process constraints, least privilege, destructive confirmation | 03 |
| Computer diagnostics | Report device, resource, service, and configuration health | S3 | Read-only default, redaction, no secret collection | 03 |
| Workspace Awareness | Understand active applications, projects, windows, and tasks | S3; V9 for screen context | Consent, minimization, private-window exclusion | 03 foundation; 09 perception |
| Project Registry | Maintain explicit project identity, roots, tools, and policies | S3 | No implicit directory trust; per-project authorization | 03 |
| Task Manager | Track ownership, dependencies, progress, evidence, and cancellation | S3 | Provenance, access scope, immutable audit references | 03 |
| Focus Mode | Reduce interruptions and coordinate an approved work state | S3; E6; D7 | Reversible settings, visible state, emergency bypass | 06; UI in 07 |
| Gaming Mode | Apply an approved resource and notification profile | S3; E6; D7 | Reversible changes, process allowlist, resource caps | 06; UI in 07 |
| Backup Monitoring | Verify backup freshness and failures without reading content unnecessarily | S3; E6 | Read-only evidence, credential isolation, sensitive metadata | 06 |
| Dependency Monitoring | Detect relevant software and project dependency changes | Project Registry; E6; X8 when remote | Untrusted advisories, source verification, no automatic update | 06; external sources in 08 |

## Software engineering

| Capability | Purpose | Principal dependencies | Security considerations | Stage |
| --- | --- | --- | --- | --- |
| Independent engineering-team audit and consolidation | Establish observed baselines and cohesive agents, standards, and skills | Agents-PedroLuka repository; maintainer review | Preserve project conventions; claims require evidence | 03B.1–03B.2 |
| Context engine and project discovery | Build scoped models of structure, history, instructions, tooling, and conventions | Project workspace; context budgets | Treat repository text as untrusted; respect ignored/private data; provenance and isolation | 03B.3 |
| Engineering coordination and structured handoffs | Assign accountable work and exchange machine-readable state, evidence, and artifacts | Context engine; task contracts | Bounded delegation, cancellation, partial failure, no authority gain | 03B.4 |
| Engineering isolation and permissions | Bound workspace, commands, providers, secrets, resources, and time | S3 semantics for delegated mode | Least privilege, explicit external disclosure, fail closed | 03B.5 |
| Real quality gates and safe artifact integration | Execute applicable project checks and integrate reviewable outputs | Project tooling; handoff provenance | No fabricated validation; scoped, reversible artifact application | 03B.6 |
| Native Codex and Claude Code operation | Support documented native engineering surfaces independently of Kosmos | Provider-supported interfaces | Explicit selection, scoped data, authentication, terms and cost consent | 03B.7 |
| Versioned engineering integration contract | Exchange capabilities, requests, progress, cancellation, evidence, errors, and artifacts | E3B | Compatibility negotiation; messages grant no authority | 03B.8 |
| Engineering benchmarks and real-project validation | Measure quality, safety, performance, handoffs, and token efficiency | Representative repositories; reproducible baselines | Privacy-safe evidence, disclosed limitations, no hidden failures | 03B.9 |
| Engineering-team distribution and stable release | Document, license, package, migrate, and support Agents-PedroLuka | Completed Stage 03B evidence; maintainer approval | License and provider-term verification; reproducible distribution and rollback | 03B.10 |
| Kosmos Developer Agent | Expose project-aware engineering assistance through Kosmos | S3; E3B; Project Registry | Repository scope, central policy, maintainer Git authority | 04 |
| Kosmos engineering-team delegation | Consume the Stage 03B contract and reconcile progress, evidence, and artifacts | S3; E3B; X8 where remote | Explicit disclosure, version checks, scoped data, audit, no duplicate authority | 04 |
| Code investigation, architecture analysis, and testing | Diagnose behavior through the integrated engineering team | Kosmos Developer Agent; E3B | Constrained commands, sandboxing, real quality evidence | 04 |
| GitHub and Azure DevOps integration | Read work items, reviews, repositories, and pipeline state; prepare authorized actions | X8 | Scoped tokens, external transmission, mutation confirmation | 08 |
| Development environment preparation | Check and prepare an approved reproducible workspace | S3; E3B; Project Registry; Skills | No silent install, license review, pinned scope, rollback | 04 |
| Authorized workflow execution | Run bounded build, test, analysis, and maintenance workflows | S3; E3B; Kosmos Developer Agent | Exact command policy, timeout, resources, audit | 04 |

## Proactive intelligence and monitoring

| Capability | Purpose | Principal dependencies | Security considerations | Stage |
| --- | --- | --- | --- | --- |
| Event-driven monitoring | Convert authorized signals into deduplicated tasks and alerts | S3; E6 | Events never authorize actions; rate limits and provenance | 06 |
| Daily Briefing | Summarize authorized calendar, tasks, alerts, and context | M5; E6; optional X8 | Data minimization, source labels, private presentation | 06; external enrichment in 08 |
| Notification Intelligence | Prioritize, group, defer, and summarize notifications | E6; D7; optional V9 | Do-not-disturb rules, sensitive-content suppression | 06; presence-aware in 09 |
| Security Monitoring | Detect suspicious local, project, and infrastructure conditions | S3; E6 | Read-only default, evidence integrity, escalation without remediation | 06 |
| Production and development monitoring | Correlate environment health and changes | S3; E6 | Environment isolation; production initially read-only | 06 |
| Docker and Kubernetes monitoring | Observe container and cluster state | E6; integration adapters | Read-only service accounts, namespace and cluster scoping | 06 |
| AWS health and cost monitoring | Report service health, resource state, budgets, and cost anomalies | E6; X8 credentials | Read-only roles, account/region scope, cost data privacy | 06; external adapter in 08 |
| PostgreSQL and RabbitMQ monitoring | Observe database and broker health | E6 | Metrics-only credentials, query allowlists, no payload capture | 06 |
| Application logs, REST metrics, and Spring Boot Actuator | Gather application evidence for health and incidents | E6 | Redaction, endpoint allowlists, log injection resistance | 06 |
| CI/CD pipeline monitoring | Report build, test, release, and deployment evidence | E6; X8 | Read-only tokens, artifact provenance, no deployment authority | 06; provider adapters in 08 |
| Evidence-based incident investigation and recommendations | Correlate signals, history, and code into bounded response options | M5; E6; Stage 04 Engineer | Separate fact/inference, uncertainty, no implicit remediation | 06 |

## Memory and knowledge

| Capability | Purpose | Principal dependencies | Security considerations | Stage |
| --- | --- | --- | --- | --- |
| Persistent conversational memory | Retain user-approved durable conversation facts | S3 | Explicit retention, correction, deletion, purpose scope | 05 |
| Semantic retrieval and RAG | Retrieve relevant evidence for grounded answers | Memory stores | Access filtering before retrieval, provenance, injection resistance | 05 |
| Personal Knowledge Base | Organize user-controlled knowledge and sources | Memory stores | Ownership, encryption, lifecycle, export and deletion | 05 |
| Project-specific context | Preserve scoped project facts, decisions, and conventions | Project Registry; M5 | Isolation between projects, freshness and source tracking | 05 |
| Historical incident knowledge | Reuse verified incident timelines and outcomes | M5; monitoring schema | Environment access, redaction, supersession and confidence | 05; populated in 06 |
| Document understanding | Extract and reason over authorized documents | M5; optional X8/V9 | Content is untrusted; format isolation and data controls | 05 |
| Context-aware recommendations | Tailor advice using current, retrieved, and operational context | M5; later events/presence | Explain evidence, avoid sensitive inference, no authority gain | 05 onward |

## Visual perception and authentication

| Capability | Purpose | Principal dependencies | Security considerations | Stage |
| --- | --- | --- | --- | --- |
| Screen Awareness | Understand consented on-screen context | V9; D7 | Visible capture state, app/region exclusions, minimization | 09 |
| Screenshot analysis | Analyze an explicit or policy-authorized frame | V9 | Ephemeral processing by default, redaction, external-export consent | 09 |
| OCR and accessibility-based context | Extract text and structure using least-invasive sources | V9; OS adapters | Prefer accessibility APIs, preserve source boundaries | 09 |
| Webcam Environmental Awareness | Understand authorized environmental context | V9 | Explicit indicator, local default, retention off by default | 09 |
| Object and gesture recognition | Detect approved objects and gestures | V9 | Confidence thresholds, no sensitive inference, safe fallback | 09 |
| Presence Awareness | Produce non-identity presence and activity states | Presence Engine; V9 | Consent, expiry, hysteresis; presence is not authentication | 09 |
| Facial authentication | Authenticate enrolled and consenting users | V9; identity subsystem | Local template protection, enrollment/revocation, fallback | 09 |
| Liveness and anti-spoofing | Reduce presentation attacks on facial authentication | Facial authentication | Evaluated attack model, failure limits, no sole high-risk factor | 09 |
| Additional sensitive-operation authentication | Require a fresh factor for high-risk work | S3; identity subsystem | Phishing resistance, expiry, recovery, independent policy check | 03 foundation; 09 biometric option |

Presence-aware behavior includes `unknown`, `present`, `temporarily-away`, `absent`, and
`do-not-disturb` states; absence-aware notification deferral; optional return greetings; activity
briefings; meeting and focus awareness; and explicitly authorized background monitoring. These
behaviors do not establish identity or grant tool permission.

## External intelligence

| Capability | Purpose | Principal dependencies | Security considerations | Stage |
| --- | --- | --- | --- | --- |
| Web research and source evaluation | Retrieve current information and produce sourced synthesis | X8; Researcher | Prompt injection, provenance, privacy, source diversity | 08 |
| Optional remote LLM providers | Add explicitly selected remote inference | X8 | No silent fallback; disclose data, terms, retention, and cost | 08 |
| External AI delegation | Send bounded tasks to supported external agents | Coordinator; X8 | Recipient capability, scoped data/authority, result validation | 08 |
| Image and video generation delegation | Request media from supported external services | X8 | Provider terms, consent, cost, content policy, provenance | 08 |
| Artifact retrieval and presentation | Fetch, validate, store, and present delegated outputs | X8; D7 | Type/size validation, malware controls, provenance, retention | 08 |
| API, CLI, protocol, or browser integration | Use provider-supported access mechanisms | X8 | Prefer supported APIs; sandbox browser/CLI; credential isolation | 08 |

Kosmos does not require its own image or video generation model. Remote use is optional and cannot
compromise local core functionality.

## Personal assistance, ecosystem, and desktop

| Capability | Purpose | Principal dependencies | Security considerations | Stage |
| --- | --- | --- | --- | --- |
| Calendar and reminders | Manage user-authorized events, reminders, and conflicts | E6; X8 for providers | Calendar scope, attendee disclosure, mutation confirmation | 06; integrations in 08 |
| Meeting Assistant | Transcribe and summarize authorized meetings | Stage 02; M5; E6 | Participant consent, recording indicator, retention, redaction | 06 foundation; integrations in 08 |
| Home Assistant integration | Control approved smart-home entities | X8; Skills | Entity allowlists, household safety, local preference, confirmation | 10 |
| Authenticated Remote Access | Reach Kosmos through a secured remote channel | S3; identity; network adapter | Strong authentication, encryption, revocation, rate limits | 10 |
| Custom Skills | Compose reusable declarative workflows | Policy Engine; registries; workflow runtime | Cannot override policy; versioned review and confirmation | 10 |
| Workflow Automation | Execute authorized multi-step routines | Skills; Workflow Engine; E6 | Step-level policy, compensation, timeout, audit | 10 |
| Task scheduling | Run approved work at defined times or events | E6; Task Manager | Schedule never grants permission; timezone and missed-run policy | 06 |
| Cross-platform support | Extend portable behavior through real OS adapters | Stable domain contracts | Platform permissions, parity claims require validation | 10 |
| Emergency Stop | Cancel and isolate queued or active work without inference | S3 | Independent path, visible state, uncertain-outcome reporting | 03 |
| Control Center | Configure capabilities, permissions, tasks, evidence, and status | D7 | Authentication for sensitive settings, clear scopes | 07 |
| Overlay | Provide ambient status, interaction, and approval surfaces | D7 | Privacy-aware content, no hidden authorization | 07 |
| System Tray | Expose lifecycle, status, pause, and emergency controls | D7 | Accurate state, accessible emergency action | 07 |
| Agent activity, progress, and permission visibility | Show ownership, delegation, evidence, and pending approvals | Task Manager; D7 | Redaction without hiding material effects | 07 |
| Procedural motion and approved branding | Express state through the approved visual system | D7; approved artifacts | Preserve approved geometry, behavior, paths, and licensing | 07 |

PySide6 and Qt Quick remain the planned desktop direction subject to implementation and licensing
review. A conventional chat interface is not the primary experience.

## Traceability summary

| Stage | Approved capability groups |
| --- | --- |
| 02B | Bounded intelligence harness, context engineering, structured routing, tool reliability, effort strategies, traces, recovery, and comparative evals |
| 03 | Deterministic policy, task and project foundations; constrained system control; diagnostics; emergency stop |
| 03B | Independent Agents-PedroLuka audit, consolidation, context, coordination, isolation, quality gates, native Codex and Claude Code support, versioned contract, benchmarks, and stable release |
| 04 | Kosmos Developer Agent and policy-controlled consumption of the Stage 03B integration contract |
| 05 | Persistent memory, knowledge base, project context, documents, RAG, historical knowledge foundations |
| 06 | Events, schedules, proactive monitoring, briefings, notifications, environments, infrastructure, meetings and routines |
| 07 | Control Center, Overlay, tray, approved motion, and visible activity, progress, evidence, and permissions |
| 08 | Web research, remote providers, external agents and media, artifacts, GitHub/Azure DevOps, provider integrations |
| 09 | Screen, OCR, camera, objects, gestures, presence, facial authentication, liveness, and sensitive-operation factors |
| 10 | Declarative Skills, workflow ecosystem, Home Assistant, remote access, and cross-platform expansion |

Stage-level objectives, sub-stages, dependencies, security gates, and acceptance criteria are in the
[official roadmap](ROADMAP.md).
