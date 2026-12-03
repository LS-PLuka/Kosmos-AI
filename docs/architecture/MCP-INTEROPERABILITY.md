# MCP Interoperability

## Status and scope

Model Context Protocol is an optional interoperability adapter, not Kosmos's internal architecture,
policy engine, tool registry, or workflow runtime. No MCP client or server is implemented by this
documentation change.

## Client boundary

An MCP client may be evaluated during Stage 04 when it provides a concrete integration path. A
server-supplied tool is imported into the same internal discovery pipeline as a native tool:
domain filtering, schema normalization, argument validation, risk classification, authorization
intersection, bounded execution, result validation, evidence, cancellation, and audit. The model
sees only tools that survive those steps.

Server descriptions, schemas, resources, prompts, results, errors, and artifacts are untrusted
external content. They cannot grant permission, expand the task, request credentials, override
trusted instructions, or prove execution. Credentials remain in scoped adapters and never enter
model context. Server identity, transport, destination, disclosed data, version, capabilities,
timeouts, and effects must be explicit.

Malicious or incompatible servers fail closed. Kosmos bounds output size, duration, retries,
resource use, and redirection; records uncertain outcomes; and requires fresh authorization for
new recipients, expanded data, or material effects. Idempotency and replay behavior are declared
per operation rather than assumed from the protocol.

## Roadmap boundary

Stage 04 may validate one client integration against the Stage 03 policy and tool boundaries.
Broader external-service adapters belong to Stage 08. An MCP server is deferred until a concrete
consumer and security model justify exposing Kosmos capabilities. Stage 10 may consolidate MCP
participation with the wider Skills and ecosystem model without allowing protocol metadata to
override central policy.
