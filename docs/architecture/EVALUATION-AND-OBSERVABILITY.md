# Evaluation and Observability

## Status and purpose

This document defines the evaluation system introduced by Stage 02B while preserving the existing
Core and voice benchmark infrastructure. Stage 02B.1 implements the first PT-BR dataset and paired
model-only/existing-harness evaluation modes; 02B.7 adds six scenarios and controlled effort probes.
No live behavioral result is claimed. Current
validation status is maintained in
[Implementation Status](IMPLEMENTATION-STATUS.md).

## Evaluation categories

| Category | Question | Typical evidence |
| --- | --- | --- |
| Traditional software tests | Do deterministic contracts and regressions behave correctly? | Pytest assertions with fakes and controlled inputs |
| Model behavioral evals | Does a named model/configuration follow the intended behavior? | Versioned cases, deterministic graders, and manual rubrics |
| Agent task-success evals | Does the bounded harness complete representative multi-step tasks? | Outcome, tool, evidence, policy, and failure-state records |
| Retrieval evals | Does access-scoped retrieval return relevant grounded evidence? | Recall@K, Precision@K, MRR, groundedness, and scope violations |
| Performance benchmarks | Is the configuration viable on target hardware? | TTFT, throughput, p50/p95 latency, CPU, GPU, RAM, VRAM, and inference counts |

Passing software tests does not validate model behavior. A valid schema does not establish factual
correctness. A successful model answer does not prove tool execution. Simulated evidence does not
prove real components, physical hardware, offline behavior, or product quality.

## Datasets and graders

Stage 02B begins a versioned, representative PT-BR dataset for intent interpretation, tool
selection and arguments, instruction following, conversation and personality, ambiguity and
failure, direct and indirect prompt injection, and authorization. Later versions add memory,
retrieval, and multi-step execution only when those capabilities exist.

Cases record purpose, input, trusted context, available tools, expected deterministic facts,
allowed alternatives, forbidden effects, grader, and sensitivity. Synthetic and real-environment
cases are labeled separately. Private conversations, credentials, recordings, and proprietary
content are excluded unless specifically consented and protected outside the repository.

Deterministic graders are preferred for schema validity, exact calculations, tool names and
arguments, policy decisions, citations, execution evidence, latency, and resource limits. Manual
rubrics remain valid for personality, clarity, ambiguity handling, and subjective quality.
LLM-as-a-judge is optional, versioned, disclosed, calibrated against human review, and never the
sole or mandatory paid evaluation mechanism.

Dataset `intelligence_baseline_pt_br` version `1.1.0` contains synthetic-public cases and explicit
manual rubrics. Its implemented scope and reproduction procedure are recorded in
[Stage 02B.1 Intelligence Audit and Baseline](../development/intelligence-baseline.md).
Dataset version `1.2.0` preserves every 1.1.0 identifier and criterion in a separate file, then
adds PT-BR trust-boundary, structured JSON instruction, supported/unsupported routing, uncertain
outcome, and quoted-tool-injection cases. JSON validity and exact typed values use a deterministic
grader; subjective criteria remain manual. Version 1.1.0 remains available as historical evidence.

Stage 02B.3 adds routing-evaluation overlay `1.0.0` for representative unchanged baseline case
identifiers. The overlay grades only intent and supported capability, plus routing inference and
correction counts. It does not change dataset prompts, baseline graders, dataset version, historical
reports, authorization, or execution evidence. Simulated tests cover conversation, operations,
ambiguity, unsupported requests, direct and indirect injection, and missing evidence. Live routing
comparison remains pending.

Stage 02B.4 adds tool-reliability overlay `1.0.0` over unchanged baseline `1.1.0` identifiers. It
grades effective selection, exact proposal arguments, ambiguity and unnecessary-tool avoidance,
denied-operation isolation, and expected failure evidence from public `OrchestrationResult`,
`ToolCall`, and `ToolResult` contracts. Focused simulated cases also cover bounded correction,
semantic replay suppression, and combined routing/generation budgets. The overlay does not rewrite
historical prompts or graders, and it does not convert simulated evidence into live model evidence.

## Comparative experiments

Use the same versioned task set to compare, when available:

1. model-only baseline;
2. model with the existing harness and tools;
3. improved context construction and routing;
4. memory and RAG after Stage 05 implementation; and
5. Skills, workflows, and deterministic verification after their implementation.

Ablations remove one change at a time where practical. Reports include task success, tool
selection and argument accuracy, groundedness, policy violations, TTFT, throughput, p50/p95
latency, CPU/GPU/RAM/VRAM, and inference count. Retrieval reports add Recall@K, Precision@K, and
MRR. Results distinguish cold and warm execution and simulated, local-real, physical, offline, and
subjective evidence.

Every report registers the exact model and artifact revision, quantization, provider, context and
effort configuration, dataset version, software revision, operating system, hardware, evidence
mode, and relevant dependency versions. Failed, skipped, unavailable, and passed are distinct.
The report summary separates deterministic outcomes from manual review and exposes latency/TTFT
p50/p95, provider-observed throughput and token counts, orchestration inference counts, and
estimated context-token-budget utilization when available. Unsupported policy-violation and system
resource metrics are explicitly unavailable. Compare historical reports on common scenario IDs
and criteria; do not compare aggregate rates across different datasets.

The performance suite contains a shared short PT-BR probe at Instant, Low, Medium, and High. It
supports controlled effort comparisons under identical prompt, model, repetitions, and warm-up
settings; it does not claim subjective quality from completion alone. Experimental controls and
Ubuntu commands are maintained in the [baseline procedure](../development/intelligence-baseline.md).

## Operational traces

Structured traces may record task and turn identifiers, component versions, route and stop reason,
context category counts, inference and tool counts, timing, resource measurements, authorization
decision references, redacted tool outcomes, evidence references, cancellation, and verification
state. They do not indiscriminately store prompts, raw user content, secrets, credentials, private
documents, recordings, or hidden model reasoning.

Trace retention is purpose-limited and configurable. Redaction must not hide whether an operation
was attempted, authorized, executed, failed, cancelled, or left uncertain. Observability is
evidence for diagnosis and evaluation, not an authorization channel.

Stage 02B.6 adds an immutable per-turn `ExecutionTrace` to the existing orchestration metrics.
It correlates the existing session identifier with a turn identifier and records only stage,
operation, outcome (`attempted`, `completed`, `failed`, `skipped`, or `uncertain`), duration,
tool name/status when applicable, terminal stop reason, and failure class. It stores neither
prompts, model output, arguments, secrets, exception messages, nor hidden reasoning. The trace is
serialized by benchmark JSON reports and remains in-memory unless the caller explicitly exports
the already privacy-safe report.

Recovery remains bounded and explicit: malformed tool proposals may consume the existing
correction budget; provider failures, deadline expiry, cancellation, authorization denial, and
uncertain execution are not replayed. Tool results distinguish successful execution from rejected
or failed proposals, while cancellation continues to propagate to the caller and conversation
confirmation remains atomic.
