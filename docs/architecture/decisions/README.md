# Architecture Decision Records

ADRs record significant cross-cutting decisions without duplicating complete specifications. The
status is one of `Accepted`, `Proposed`, `Superseded`, or `Rejected`. Technology candidates remain
unresolved in the relevant specification until an accepted ADR selects them.

## Process

Use the next four-digit number. Record context, decision, rationale, considered alternatives,
consequences, and canonical references. An accepted ADR changes only through a later superseding
ADR; historical text remains intact. Proposals do not authorize implementation or dependencies.

## Inventory

| ADR | Status | Decision |
| --- | --- | --- |
| [0001](0001-evolve-core-orchestrator.md) | Accepted | Evolve Core Orchestrator as the agent harness |
| [0002](0002-context-trust-and-budgeting.md) | Accepted | Build task-specific, trust-labeled, measured context |
| [0003](0003-provider-independent-structured-inference.md) | Accepted | Make structured inference optional and provider-independent |
| [0004](0004-deterministic-tool-execution.md) | Accepted | Keep tool authority and execution deterministic |
| [0005](0005-shared-inference-and-effort.md) | Accepted | Share bounded inference resources and evidence-based effort policies |
| [0006](0006-evaluation-evidence-model.md) | Accepted | Separate evaluation categories and evidence modes |
| [0007](0007-stage-05-memory-and-rag.md) | Accepted | Implement durable memory and RAG in Stage 05 |
| [0008](0008-external-engineering-and-mcp-boundaries.md) | Accepted | Keep external engineering and MCP behind central policy adapters |
| [0009](0009-stage-03-1-permission-contracts.md) | Accepted | Add typed Stage 03.1 policy contracts while preserving PURE-only execution |

Unresolved selections include memory storage, vector search, embedding models, reranking, exact
context allocations, model/quantization promotion, and the first justified MCP client use case.
