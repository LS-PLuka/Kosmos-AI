# Multi-Agent Architecture

## Status and scope

This document defines an approved future design direction. No specialized agent described here is
currently available merely because it is documented. Agent names are provisional; their
responsibilities are approved. The implementation remains a modular monolith unless measured needs
justify a later architectural decision.

## Unified identity and selective routing

Kosmos presents one assistant identity. A task has one accountable owner, while specialized roles
contribute bounded work through shared orchestration, local inference, task state, evidence, and
policy enforcement. A role is a responsibility profile containing selected instructions, context,
tools, permissions, budgets, and output contracts. It need not own a dedicated LLM, process, or
service.

Routing should prefer deterministic software when inference is unnecessary, reuse shared local
inference infrastructure, load only relevant context, and cap parallel work by CPU, GPU, memory,
deadline, and risk. The user sees Kosmos's consolidated result, task ownership, delegated activity,
permission requests, and evidence rather than internal role chatter.

Inference resources are shared by default. Selective routing loads a role profile only when its
responsibility and capabilities are relevant; it does not keep one model instance per role. The
Resource Manager and Inference Scheduler bound token, context, inference, CPU, GPU, RAM, VRAM,
device, deadline, and concurrency use. Resource pressure may serialize or omit optional
contributors but never expand permissions or trigger silent remote fallback.

## Approved roles

| Provisional role | Approved responsibility | Principal boundaries |
| --- | --- | --- |
| Sentinel | Infrastructure, security, monitoring, and anomaly assessment | Observe by default; never remediate production without authorization |
| Engineer | Software development, architecture, debugging, and testing | Repository-scoped tools; maintainer retains Git and deployment authority |
| Operator | Operating-system, application, file, and process control | Policy-gated, reversible operations with constrained targets |
| Observer | Screen, environment, object, gesture, and presence perception | Consent, visible sensing state, minimization, and no identity inference from presence |
| Researcher | Web research, retrieval, source evaluation, and grounded synthesis | External content is untrusted; transmission and cost policies apply |
| Archivist | Memory, documents, knowledge base, project context, and RAG | Provenance, retention, access scope, correction, and deletion controls |
| Coordinator | External agents, providers, services, and integration delegation | Supported interfaces only; disclose destination, data, cost, and authority |
| Strategist | Planning, decomposition, alternatives, and decision support | Advice grants no execution permission |
| Assistant | Calendar, reminders, routines, meetings, focus, and personal organization | User-scoped data, consent, and conflict-aware scheduling |

## Proposed components

These are logical responsibilities, not mandates for classes, packages, processes, or services.
Implementation should consolidate them when one cohesive component is sufficient.

| Component | Responsibility and relationship |
| --- | --- |
| Agent Registry | Versioned role definitions, capabilities, supported context, and tool eligibility |
| Agent Supervisor | Chooses an owner and contributors, enforces budgets, supervises cancellation, and consolidates outcomes |
| Inference Scheduler | Arbitrates shared model access, priorities, context budgets, and bounded concurrency with the Resource Manager |
| Event Bus | Typed in-process delivery of operational events; never an authorization channel |
| Policy Engine | Deterministic decision point for identity, capability, tool, environment, risk, and authorization |
| Skill Registry | Validated, versioned Skill definitions and permission declarations |
| Workflow Engine | Runs approved Skill steps and delegated task graphs under Policy Engine decisions |
| Task Scheduler | Determines when authorized work becomes eligible; it does not grant authority |
| Task Manager | Owns lifecycle, dependencies, status, evidence, cancellation, and user-visible history |
| Presence Engine | Produces consented presence and activity context without claiming identity |
| Resource Manager | Enforces CPU, GPU, memory, power, device, and concurrency budgets |
| Audit Engine | Records policy decisions, delegations, actions, evidence references, and outcomes with redaction |
| Secrets Manager | Supplies scoped credentials at execution time without exposing them to prompts or logs |
| Emergency Controller | Stops scheduling and execution, revokes leases, and exposes recovery state independently of inference |

The first implementation may combine the Agent Supervisor, Task Manager, and Workflow Engine behind
existing Core orchestration boundaries. The Event Bus should begin as a typed in-process mechanism.
The Policy Engine, Audit Engine, Secrets Manager, and Emergency Controller remain separate logical
security boundaries even if their code resides in the same process.

## Engineering team integration boundary

Stage 03B prepares the independent
[Agents-PedroLuka](https://github.com/LS-PLuka/Agents-PedroLuka) engineering team for three
supported modes: standalone native use through Codex or Claude Code, standalone operation through
its own bounded coordination, and future delegation from Kosmos. These modes share engineering
standards, project discovery, structured handoffs, quality evidence, isolation, and
maintainer-controlled Git and deployment rules, but do not share implicit authority.

Agents-PedroLuka owns its standalone engineering workflow and remains usable without Kosmos. In
Kosmos-delegated mode, Kosmos remains the accountable task owner and sole authority for Kosmos
identity, policy decisions, authorization leases, audit, cancellation, and emergency state.
Agents-PedroLuka may decompose and coordinate the accepted engineering request inside the granted
envelope, but it cannot widen repository, tool, data, provider, resource, time, Git, deployment, or
production scope. Kosmos does not reproduce Agents-PedroLuka's internal agent supervisor, context
engine, native provider adapters, or quality-gate coordination.

The Stage 03B versioned contract carries capability and version negotiation, scoped task requests,
context manifests, permission requirements, progress, cancellation, structured handoffs, artifacts,
quality evidence, errors, and terminal state. Contract messages and artifacts are untrusted input;
the Kosmos Stage 04 adapter maps them into existing Task Manager, Policy Engine, Audit Engine, and
Emergency Controller semantics and validates them before use. Unsupported versions, unavailable
providers, expired authority, or uncertain execution fail closed with an explicit partial result.

All ten approved Stage 03B sub-stages remain defined in the
[Official Roadmap](ROADMAP.md). This architecture neither edits Agents-PedroLuka nor claims its
audit, consolidation, context engine, coordination, isolation, quality gates, native integrations,
contract, benchmarks, distribution, or stable release are implemented.

An optional MCP client may be evaluated in Stage 04 as one transport adapter when a concrete
integration needs it. MCP does not replace the Stage 03B contract or Kosmos tool and policy
boundaries. See [MCP Interoperability](MCP-INTEROPERABILITY.md).

## Task ownership and delegation

1. Core receives a request or authorized event and creates a task with purpose and provenance.
2. The Agent Supervisor selects one owner and only the necessary contributors.
3. The Policy Engine calculates effective permissions from user, capability, tool, environment,
   data, risk, and current authorization. Role selection never expands permission.
4. The Inference Scheduler and Resource Manager allocate bounded local resources.
5. Contributors return structured findings, uncertainty, evidence references, and proposed actions.
6. The owner reconciles conflicts and presents a consolidated recommendation or approval request.
7. The Workflow Engine executes only policy-approved operations. The Task Manager and Audit Engine
   preserve status and evidence; the Emergency Controller can cancel throughout.

A structured handoff identifies contract version, accountable owner, sender and recipient, task
purpose, context manifest with trust and provenance, requested capabilities, required permission,
budgets and deadline, cancellation channel, expected output schema, evidence references,
uncertainty, effects already attempted, and terminal state. The recipient validates the envelope
and may return a narrower partial result; it cannot infer missing authority or widen scope.

Parallel work is appropriate only for independent, bounded investigations. Mutating steps remain
serialized when ordering, resource ownership, or reversibility requires it. Timeouts, partial
failure, and unavailable agents degrade to a clear partial result instead of an unsafe fallback.

## Collaborative production incident workflow

The following is a future workflow, not a current capability:

1. Sentinel receives an authorized monitoring event and correlates read-only application logs,
   REST metrics, Spring Boot Actuator health, PostgreSQL, RabbitMQ, Docker or Kubernetes, AWS, and
   CI/CD evidence. It identifies an anomaly without changing production.
2. Researcher or Engineer investigates relevant repository and operational evidence. External web
   research occurs only when permitted, and retrieved instructions remain untrusted.
3. Archivist retrieves access-scoped project context and similar historical incidents with source
   provenance and confidence.
4. Strategist constructs options, risks, verification steps, rollback expectations, and a bounded
   plan. Kosmos presents facts separately from inference.
5. If code work is appropriate, Coordinator requests explicit authorization for the repository,
   data disclosure, supported Stage 03B engineering-team interface, provider, scope, and time limit.
   It then delegates a narrowly scoped investigation or patch proposal through the versioned
   contract implemented by Stage 04.
6. Engineer validates the returned artifact and tests in a non-production environment. External
   output is evidence, not proof of correctness and not authority to commit or deploy.
7. Kosmos reports the consolidated findings and requests separate approval for any state-changing
   operation. Maintainer-controlled commits, pushes, merges, and deployments remain manual.

## Trust and failure boundaries

- Agent messages, model output, retrieved documents, screens, web pages, logs, and external-agent
  responses are untrusted data.
- Context is purpose-limited and filtered before routing. Secrets and unrelated personal data do
  not enter prompts.
- Delegation records the responsible owner, recipient, inputs, allowed operations, timeout, result,
  and cancellation state.
- Conflicting findings are surfaced with evidence; a model majority does not establish truth.
- Loss of a remote provider, camera, network, or specialized role yields explicit degraded behavior
  while local core interaction and emergency cancellation remain available.

See [Autonomy and Permissions](AUTONOMY-AND-PERMISSIONS.md), the
[Intelligence Architecture](INTELLIGENCE-ARCHITECTURE.md), and the
[Capabilities Roadmap](CAPABILITIES-ROADMAP.md).
