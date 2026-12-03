# Context Engineering

## Status and scope

This document defines the Stage 02B direction for dynamic, task-specific context construction. It
extends the implemented Stage 01 character-budgeted selection without claiming token-aware
construction, summarization, memory, or retrieval is implemented. Persistent memory and RAG belong
to Stage 05.

## Context contract

The harness constructs context for one inference from separately labeled sources:

1. trusted institutional and policy instructions;
2. conversational personality only when the inference is user-facing;
3. the current user request and trusted task state;
4. selected recent conversation;
5. future access-scoped memories and retrieved evidence;
6. applicable tool schemas, calls, and real results; and
7. explicit output, budget, and stop requirements for the current inference.

Specialized internal inference uses a narrow task prompt and output contract. It must not inherit
conversational personality, unrelated history, broad tool catalogs, or private data by default.
System instructions, current input, active structured protocol data, and required evidence are
never silently truncated. If required content does not fit, the harness returns a controlled
context-limit outcome.

## Trust boundaries

Trusted instructions originate only from versioned Kosmos configuration and deterministic policy.
User text expresses intent but cannot alter system policy. Conversation, memory, retrieved files,
web content, repository instructions, tool results, external agents, voice transcripts, screens,
and MCP responses are labeled untrusted data with provenance. Quoted or retrieved instructions do
not move into the trusted instruction tier.

No context source grants authorization. The executor obtains effective permission independently
from identity, capability, tool, target, environment, risk, and a current authorization decision.

## Budgeting and compaction

The implemented Conversation Engine selects at most ten prior complete turns and 8,000 content
characters. Core applies a separate 10,000-character serialized-input budget after its response
reserve and accounts for framing, tool schemas, calls, and results. These are conservative software
limits, not token counts. Character-to-token ratios vary by language, JSON, model, and tokenizer;
the limits cannot prove that an inference fits a provider window or that capacity is used well.

Stage 02B may introduce provider-reported or measured token accounting, but exact allocations must
be benchmarked rather than prescribed here. A context plan reserves response capacity, records the
estimated or exact counting method, prioritizes required active state, and exposes content-free
selection metrics. It also counts every additional correction or verification inference against
the turn budget.

History compaction may first use deterministic removal of complete older turns. Optional summaries
must be versioned, labeled as derived and fallible, retain source ranges, avoid secrets, and never
replace required active evidence. Summarization is not persistent memory. A user must be able to
distinguish quoted source, deterministic extraction, model summary, and model inference.

## Future memory and retrieval input

Stage 05 may supply access-scoped memory and retrieval results through an explicit context port.
The harness accepts only the minimum relevant evidence with provenance, freshness, confidence or
retrieval score where meaningful, and source references. It does not search every store or inject
all available memory. Conflicts remain visible; a summary cannot silently choose a fact.

## Observability and acceptance direction

Privacy-preserving metrics include source categories, item and character/token counts, selection
and omission reasons, response reserve, compaction method, inference count, and context-limit
outcomes. Raw prompts, private content, credentials, and hidden model reasoning are not operational
telemetry defaults.

Stage 02B validation must compare the existing character baseline with improved construction on a
versioned PT-BR dataset. It must measure task success, instruction adherence, tool accuracy,
latency, inference count, and resource use before changing default allocations.
