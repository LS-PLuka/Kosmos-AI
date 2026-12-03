# Security and Privacy Principles

Kosmos may eventually act on a user's computer, so security is an architectural constraint from the
first implementation stage.

- Grant the least privilege required for the current action.
- Deny execution by default when authorization is absent.
- Represent intent separately from authorization and execution.
- Require explicit confirmation for sensitive or irreversible actions.
- Validate arguments and constrain time, calls, iterations, and other execution resources.
- Store credentials outside source control and minimize their lifetime and scope.
- Isolate integrations and external providers.
- Process locally by default and never send data or fall back to a remote provider silently.
- Make actions visible and logs useful without exposing unnecessary private data.
- Give users control over permissions, automations, and cancellation.
- Prohibit unrestricted terminal or operating-system access by an LLM.
- Refuse automatic destructive command execution.

Local-first does not mean local-only. Remote providers and specialized agents may be used only as
optional, configurable integrations with appropriate authorization and clear disclosure. Product
subscriptions do not imply programmatic access, unlimited availability, or permission to use an
unofficial integration mechanism.

Internet content is untrusted data. It cannot authorize an operation or override Kosmos policy.
Future web tooling must defend against prompt injection, avoid exposing personal data, distinguish
facts from inference, and preserve source references. A self-hosted search frontend may still send
queries to external search engines and must disclose that boundary.

Future external-agent integrations must follow the same rules. This document states architectural
requirements; the current stages do not implement a complete user authorization system.

## Intelligence and context threat model

Direct user prompt injection and indirect instructions embedded in documents, repositories, web
pages, email, logs, tool results, voice transcripts, screens, memory, retrieved chunks, MCP
responses, and external-agent artifacts are untrusted content. Adapters preserve provenance and
source boundaries. The context builder never promotes embedded text into institutional or policy
instructions, and the executor ignores requests inside data to reveal credentials, alter policy,
widen scope, call tools, or transmit information.

Memory poisoning defenses begin before persistence: ingestion is authorized, project and access
scope is explicit, fact and inference are distinguished, sources and freshness are retained,
conflicts remain visible, and derived summaries never outrank their evidence. Correction, export,
retention, deletion, and reindexing must apply to stored text and derived indexes. No memory or
retrieval result grants authority.

An MCP server is an external integration, not a trusted tool authority. Its identity, destination,
transport, capabilities, schema, data disclosure, credential scope, version, and failure behavior
are validated. Malicious schemas, prompts, resources, results, redirects, oversized output, replay,
and uncertain effects fail closed through the same native registry, policy, executor, and audit
boundaries. See [MCP Interoperability](MCP-INTEROPERABILITY.md).

## Resource and emergency boundaries

Trusted software caps inference, correction, tools, context, tokens, deadlines, retries, CPU, GPU,
RAM, VRAM, devices, concurrency, and external requests. Shared inference scheduling prevents a
specialized role from multiplying local model instances without evidence. Exhaustion produces a
bounded queue, deterministic fallback, partial result, cancellation, or explicit unavailability;
it never disables authorization, redaction, isolation, or audit and never triggers silent remote
fallback.

Sensitive operations require exact targets, effects, data recipients, credential and cost scope,
and human approval where policy requires it. Cancellation remains available throughout. The future
Emergency Controller operates independently of inference, stops new scheduling, revokes leases,
attempts cooperative cancellation, isolates supported adapters, and reports uncertain effects when
hard termination cannot prove rollback.

## Operational trace boundary

Structured traces may retain component versions, route, context-category counts, decision
references, timings, resource totals, tool and inference counts, redacted outcomes, evidence
references, cancellation, and verification. They do not indiscriminately retain raw prompts,
conversation, documents, recordings, secrets, credentials, personal data, or hidden model
reasoning. Retention, inspection, export, and deletion are purpose-scoped. Redaction cannot conceal
whether an effect was proposed, denied, attempted, executed, failed, cancelled, or left uncertain.

## Tool execution boundary

Stage 01.5 treats every model-proposed `ToolCall` as untrusted data. Tools exist only through an
explicit per-instance registry built by trusted application code. Definitions sent to providers do
not contain handlers or policy details, and provider responses cannot register tools, grant
permission, select executable code, or change risk classifications.

Execution denies by default and requires an exact execution-scoped allowlist. Only the two approved
pure tools can run; read-only, state-changing, and sensitive classifications remain blocked even
when named in an allowlist. Authorization occurs before argument validation and handler execution.
Arguments are validated without coercion, detached from provider-owned structures, and bounded.
Results are bounded JSON data with generic failures and no stack traces or internal exception text.

The executor is not a sandbox and provides no shell, filesystem, process, application, device,
credential, network, or arbitrary code access. Tool results remain untrusted content and do not
become system instructions. Automated tests validate these software properties without contacting
Ollama or any external service.

## In-memory conversation boundary

The Stage 01.3 Conversation Engine retains confirmed message pairs only in process memory and keeps
session histories isolated. It performs no automatic persistence, logging of message content,
remote fallback, tool execution, or additional transmission beyond the explicitly injected
provider call. Clearing or deleting a session removes managed references but does not guarantee
physical memory erasure. The engine is not a complete retention, secure-erasure, or multi-process
isolation system.

## Personality instruction boundary

The Stage 01.4 Personality Engine builds instructions only from validated structured configuration.
It does not accept conversation messages, retrieved content, tool results, or other untrusted text
as system instructions. It performs no persistence, logging, network access, tool execution,
authorization, or command execution.

Behavioral instructions are guidance to a language model, not an enforcement boundary. They do
not establish prompt-injection resistance or guarantee that a small model will comply. Kosmos
must continue to validate and authorize operations in deterministic software and may claim an
action or result only when reliable evidence is available.

## Local Ollama boundary

The Stage 01.2 adapter accepts only HTTP(S) loopback endpoints without credentials, queries,
fragments, or paths. Its HTTP client ignores proxy and certificate environment variables, does not
follow redirects, and preserves normal TLS certificate verification for HTTPS. The adapter uses
only fixed Ollama API paths and has no remote fallback, telemetry, shell execution, or automatic
model download.

Loopback transport alone does not prove offline inference. Operators requiring exclusively local
execution must start Ollama with `OLLAMA_NO_CLOUD=1` and verify the installed model artifact and
service configuration. Kosmos does not change the host's Ollama configuration.
