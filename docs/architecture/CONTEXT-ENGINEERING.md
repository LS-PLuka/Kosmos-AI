# Context Engineering

## Status and scope

This document defines the implemented Stage 02B.2 foundation for dynamic, task-specific context
construction. It evolves the Stage 01 conversation selector and Core fitting policy; it does not
introduce a competing orchestration layer. Persistent memory, embeddings, retrieval, RAG, and
automatic summarization remain unimplemented and belong to later approved scope.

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

## Implemented categories and profiles

Every selected source is measured under a stable category, priority, and trust boundary. Mandatory
instructions and the current request are mandatory; complete prior conversation turns are normal
priority; applicable tool schemas are high priority; active structured calls and results are
mandatory. Only versioned policy and deterministic registry definitions are trusted policy.
Requests, history, model-produced calls, and real tool results remain untrusted data and grant no
authority.

The `conversational` profile includes deterministic personality and institutional instructions.
The `specialized_internal` profile requires a narrow caller-supplied task instruction and omits
conversational personality and unrelated institutional prose. Both use the same Conversation Engine,
Core orchestrator, provider ports, fitting policy, cancellation, streaming, and evidence paths.

Stage 02B.3 structured intent classification also declares `specialized_internal` directly on its
provider-independent request. Its narrow routing instruction and current untrusted request are the
only prompt content; conversational personality, institutional prose, history, tools, permissions,
and executors are absent. Routing remains optional and is not inserted into direct conversation.

When Stage 02B.4 callers opt into routing for an orchestrated turn, routing and tool requests remain
separate contexts but share the outer deadline and effort-policy inference budget. Routing output
contributes a content-free relevance filter only. Tool definitions, authorization, calls, and
results continue through the existing tool-context fitter; no routing text is promoted to trusted
authorization or persisted conversation state.

## Budgeting and compaction

The Conversation Engine retains its ten-turn and 8,000-content-character safeguards. Its broad
16,384-token estimate with a 2,048-token response reserve prevents pathological direct use without
pre-empting the integrated policy. Core is authoritative for provider requests: it retains the
12,000-character total and 2,000-character response reserve while also applying a 4,096-token
estimated total and a 1,024-token response reserve. Core estimates the fully serialized payload,
including framing, tool schemas, calls, and results.

The development CLI, live benchmark harness, and voice entry points derive that token window from
the validated `ollama_context_length` setting. The reserve is the smaller of 1,024 tokens or one
quarter of a smaller configured window. This configuration remains a Kosmos context contract; it
does not expose an Ollama-specific tokenizer through business interfaces.

Preventive estimation is `conservative_estimate_v1`: the larger of one token per three UTF-8 bytes
or 1.5 times a lexical approximation that treats punctuation separately and chunks long terms.
This is intentionally dependency-free and adds headroom for multilingual text, JSON, and technical
identifiers, but it is not an exact tokenizer or a mathematical upper bound for every model.
Character safeguards therefore remain active. If mandatory instructions, the current request, tool
schemas, or an active structured exchange do not fit, Core returns a controlled context-limit
outcome rather than truncating them. Only complete oldest confirmed turns may be omitted.

Provider-reported `prompt_eval_count` is recorded after inference in `InferenceMetrics` as actual
provider evidence. It is never substituted by the preventive estimate. Composition metrics expose
the method, exactness flag, limitation, selected and omitted item counts, characters, estimated
tokens, utilization inputs, profile, category, priority, and trust label without logging content.

Exact preventive Qwen token counting is unavailable through the current provider-independent port.
Ollama reports prompt usage only after a completed response; adding a model-specific tokenizer
would add coupling and a mandatory dependency without current evidence. Default allocations remain
provisional until paired live Qwen runs compare estimates with provider-reported counts.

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
