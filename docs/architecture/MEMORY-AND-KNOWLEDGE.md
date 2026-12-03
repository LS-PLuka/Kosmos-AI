# Memory and Knowledge Architecture

## Status and stage boundary

Persistent memory, embeddings, retrieval, and RAG are planned for Stage 05. Stage 02B may define a
future context input and evaluate synthetic retrieval fixtures, but it does not implement durable
memory, a vector store, document ingestion, or a complete RAG system.

## Logical memory categories

| Category | Purpose | Persistence direction |
| --- | --- | --- |
| Working memory | Active request, temporary conversation, plan, tool evidence, and task state | Bounded by session or task unless explicitly promoted |
| Semantic memory | User-approved durable facts, concepts, preferences, and project knowledge | Selective, provenance-bearing records |
| Episodic memory | Events, decisions, completed tasks, and historical incidents | Time-scoped records with source and outcome |
| Procedural memory | Approved reusable procedures, conventions, and Skills | Versioned definitions, not inferred permission |

These are logical categories, not requirements for independent databases or services. A cohesive
local store may support several categories while preserving type, access, project, retention, and
provenance boundaries.

## Memory lifecycle

Persistence is selective and purpose-bound. A record distinguishes quoted fact, deterministic
extraction, user assertion, external source, and model inference. It carries provenance, scope,
creation and observation times, freshness expectations, sensitivity, retention, and supersession
state. Conflicts are not silently overwritten: deterministic keys may select a current structured
value, while ambiguous claims remain multiple sourced assertions until corrected or resolved.

Users must be able to inspect, correct, export, and delete eligible records. Deletion propagates to
indexes and derived embeddings within a documented lifecycle. Sensitive categories default to no
retention or explicit opt-in, with access checks before retrieval and redaction from operational
traces. No memory, retrieved record, or learned preference grants authorization.

Memory poisoning defenses include authorized ingestion, source labeling, project isolation,
schema validation, content/instruction separation, freshness and conflict checks, bounded
promotion from conversation, and adversarial evaluation. Model-generated summaries are derived
artifacts, never stronger evidence than their sources.

## Incremental RAG pipeline

1. Authorize the source, purpose, scope, retention, and ingestion operation.
2. Extract and normalize content while preserving document, location, access, and revision
   provenance.
3. Chunk according to measured document structure and retrieval behavior.
4. Produce embeddings only for content suitable for approximate semantic retrieval.
5. Store text, metadata, and optional vectors under the same access and deletion scope.
6. Filter access before retrieval; then perform exact text, vector, or optional hybrid search.
7. Optionally rerank within a bounded candidate set when evaluation justifies the cost.
8. Construct minimum relevant context with source references and trust labels.
9. Generate a grounded response that distinguishes source claims from inference.
10. Update, remove, or reindex records when sources, permissions, models, or chunking change.

Permissions, authorization leases, structured configuration, exact identifiers, and data requiring
deterministic equality or relational queries are not vectorized as an authority mechanism.

## Technology candidates and evaluation

SQLite, FTS5, exact vector search, `sqlite-vec`, and lightweight multilingual embedding models are
candidates, not approved dependencies. Selection requires a concrete Stage 05 experiment covering
license and distribution terms, PT-BR retrieval quality, migration and deletion, database size,
CPU latency, RAM, offline operation, and contention with the generative model on the target Ryzen 5
5500, RTX 3050 6 GB, and 16 GB RAM system.

The initial implementation should prefer the simplest local design that meets measured recall and
latency. Exact vector search may be sufficient at personal scale. Custom Transformers,
self-attention implementations, and model training are outside this architecture.
