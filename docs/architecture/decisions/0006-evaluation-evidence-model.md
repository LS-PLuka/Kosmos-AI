# ADR-0006: Separate Evaluation Categories and Evidence Modes

- **Status:** Accepted
- **Decision date:** 2026-12-03

## Context

Automated software tests cannot establish model behavior, physical audio, retrieval quality, or
product approval. A single aggregate pass count obscures those boundaries.

## Decision

Maintain separate software, model-behavior, agent-task, retrieval, and performance evaluations.
Version PT-BR datasets and configuration metadata. Prefer deterministic graders and real execution
evidence; retain manual rubrics for subjective behavior. LLM-as-a-judge is optional and never the
sole mandatory paid mechanism.

## Rationale and alternatives

One blended score and simulated-to-real promotion were rejected because they create unsupported
claims. Mandatory remote judging was rejected for privacy, cost, reproducibility, and local-first
reasons.

## Consequences

Reports distinguish cold/warm and simulated/real/physical/offline evidence. Every promotion needs
traceable model, artifact, dataset, software, configuration, and environment identifiers.

## References

[Evaluation and Observability](../EVALUATION-AND-OBSERVABILITY.md),
[Implementation Status](../IMPLEMENTATION-STATUS.md)
