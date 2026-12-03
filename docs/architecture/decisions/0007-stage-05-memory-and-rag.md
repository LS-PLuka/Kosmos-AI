# ADR-0007: Deliver Durable Memory and RAG in Stage 05

- **Status:** Accepted
- **Decision date:** 2026-12-03

## Context

Stage 02B needs a future context boundary, but durable memory requires lifecycle, access, deletion,
retrieval, poisoning, and resource decisions beyond harness consolidation.

## Decision

Implement working, semantic, episodic, and procedural memory categories and the incremental RAG
pipeline in Stage 05. Reuse shared local infrastructure where cohesive. Treat SQLite, FTS5, exact
vector search, `sqlite-vec`, and multilingual embedding models as candidates pending evaluation.

## Rationale and alternatives

Adding persistence or embeddings during Stage 02B was rejected as stage expansion. Requiring one
database per category and selecting a vector technology before measurement were rejected as
speculative. Vectorizing permissions and exact configuration was rejected as unsafe.

## Consequences

Stage 02B may use synthetic retrieval fixtures but cannot claim memory or RAG. Stage 05 must cover
provenance, conflicts, freshness, user control, poisoning, deletion, reindexing, offline behavior,
and generative-model resource contention.

## References

[Memory and Knowledge Architecture](../MEMORY-AND-KNOWLEDGE.md),
[Official Roadmap](../ROADMAP.md)
