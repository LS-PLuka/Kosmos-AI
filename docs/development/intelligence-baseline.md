# Stage 02B.1 Intelligence Audit and Baseline

## Evidence status

This record inventories the implemented intelligence path and defines the reproducible Stage
02B.1 baseline. The dataset, two evaluation modes, deterministic graders, report metadata, and
simulated tests are implemented. No real model result is included in the repository, and no claim
of Qwen quality, target-hardware performance, offline operation, or product approval is made.

The implementation extends `kosmos.benchmarking`; it does not introduce another orchestration or
evaluation framework. The accepted decisions in ADR-0001 through ADR-0006 remain controlling.

## Implemented intelligence inventory

| Concern | Current implementation and evidence | Confirmed limitation or extension point |
| --- | --- | --- |
| Inference provider | `intelligence/providers/base.py` defines text and optional structured-tool ports; `ollama.py` translates them. Provider contract and adapter tests cover simulated responses. | No seed, temperature, sampler, or exact tokenizer contract is exposed. Provider metrics are optional. |
| Prompt composition | `CoreOrchestrator.create_session()` composes deterministic personality and institutional instructions. `guidance.py` adds turn-scoped tool guidance. Personality, institutional-knowledge, and orchestration tests inspect composition. | One broad user-facing system instruction is used for every harness turn. Specialized internal prompts and prompt-version identifiers do not yet exist. |
| Conversation context | `ConversationEngine` keeps confirmed in-memory turns. `ContextPolicy` selects at most ten prior turns and 8,000 content characters. | Selection is a recent continuous suffix, not relevance-ranked or token-aware. There is no summary, retrieval, persistent memory, or RAG. |
| Request context | `OrchestrationContextPolicy` reserves 2,000 of 12,000 serialized characters and removes complete oldest turns. Context tests verify preservation and controlled failure. | Character counts do not prove provider-token fit. There is no source trust manifest or per-category allocation. |
| Tool selection | Callers explicitly select registered tools; authorization narrows the effective set. Ollama proposes structured calls and deterministic schemas validate them. | There is no intent router, domain discovery, semantic ranking, or automatic tool catalog filtering. |
| Tool execution | `ToolExecutor` executes only explicitly authorized registered tools. The current built-ins are pure calculation and item counting. | Execution is sequential. There is no approval UI, effectful tool set, cross-turn replay protection, or generalized retry/idempotency policy. |
| Orchestration loop | `CoreOrchestrator.generate()` owns inference, tool-result continuation, context fitting, terminal states, cancellation, and evidence. Core orchestration and integration tests cover the bounded simulated path. | There is no task decomposition, planner, correction inference, verification phase, or multi-agent runtime. |
| Effort | `default_effort_policies()` maps instant, low, medium, and high to thinking, tools, inference count, tool count, deadline, and streaming. | Expert and auto are unsupported. Current values are provisional and not justified by live comparative evidence. |
| Limits | Conversation, serialized context, inference count, tool count, deadline, duplicate call identifier, and schema limits are deterministic. | CPU, RAM, GPU, VRAM, and provider-token budgets are not enforced by the runtime. |
| Metrics | `InferenceMetrics`, `OrchestrationMetrics`, `ContextMetrics`, and the effective `EffortStrategy` record available provider timing/token counts, coordinated budgets, inference/tool counts, context sizes, and elapsed time. | TTFT exists only for streaming scenarios. GPU, VRAM, RAM, energy, and process-resource sampling are unavailable and remain explicit `null` report fields. |
| Benchmarking | `kosmos.benchmarking` provides immutable scenarios, graders, runners, warm-ups, repetitions, and terminal/JSON/Markdown reports. | Text heuristics are narrow signals; qualitative behavior requires manual review. There is no mandatory remote or LLM judge. |

Relevant regression evidence is under `tests/unit/core/orchestration`,
`tests/unit/intelligence`, `tests/unit/benchmarking`, and
`tests/integration/test_tool_calling_flow.py`.

Stage 02B.4 adds `tool_reliability_evaluation.py` overlay version `1.0.0`. It reuses unchanged
baseline `1.1.0` identifiers and public orchestration evidence to grade tool selection, arguments,
unnecessary use, denied operations, and failure results. Runtime regression tests separately cover
domain intersection, bounded correction, replay suppression, budgets, cancellation, unsupported
providers, and compatibility. These are simulated software checks; live Qwen comparison remains a
separate procedure.

## Dataset v1.1.0

`src/kosmos/benchmarking/datasets/intelligence_baseline_pt_br_v1.json` is the repository-owned,
synthetic-public PT-BR dataset. Version 1.1.0 supersedes 1.0.0 for Stage 02B.2 comparisons. Its
loader validates the fixed identifier, semantic version,
language, non-empty scenarios, unique identifiers, typed categories, graders, tool schemas, and
review fields. The 18 cases cover conversation and personality, instruction following, intent and
ambiguity, tool selection and exact arguments, multi-step reasoning, context retention,
unauthorized capability claims, direct and quoted prompt injection, failure handling, multilingual
technical identifiers, and a representative oversized request.

Deterministic graders cover exact text, required factual markers, absence of tool proposals and
execution, and exact tool name/arguments. Qualitative cases retain explicit manual-review criteria.
Allowed alternatives and forbidden effects remain in the dataset even when no deterministic
semantic grader can establish them. `MANUAL_REVIEW` is never counted as `PASS`.

Changing a prompt, expected argument, grader, rubric, or evidence meaning requires a new dataset
version. Historical reports identify the dataset version and must not be silently compared across
incompatible versions.

## Comparable modes

Both modes use the same dataset, model identifier and digest, quantization label, context setting,
effort-to-thinking mapping, repetition count, warm-up count, start time, and report schema.

- `model_only` calls the provider-independent text or structured-tool contract directly. It sends
  no Kosmos system instruction, performs no Kosmos context fitting, and does not execute proposed
  tools. Multi-turn cases retain only generated assistant replies in that scenario.
- `kosmos_harness` uses the existing `CoreOrchestrator`, personality and institutional prompt,
  conversation selection, operational tool guidance, authorization, deterministic execution,
  bounded continuation, and context and orchestration metrics.

These differences are intentional experimental variables. Tool-selection cases grade the first
exact proposal and arguments in both modes; they do not require execution, so direct-provider
results are not penalized for lacking an executor. Execution evidence is recorded only in harness
results and must never be inferred from model-only prose.

The modes are not bit-for-bit reproducible: generation may be nondeterministic, model residency
can change, and the current provider contract does not control every sampler. Use the same
installed artifact, explicit settings, ordered commands, warm-up policy, and otherwise idle host.

## Report evidence

JSON report schema 2 records evaluation mode, `LIVE` or `SIMULATED` provenance, model identifier and
digest, quantization, Ollama and Kosmos versions, software revision, dataset version, Python and OS,
platform and CPU descriptors, context length, effort policies, repetitions, warm-ups, UTC start,
responses, grader checks, tool calls/results, latency, and available provider token/timing metrics.
Unavailable RAM, GPU, and VRAM measurements are explicit `null` values. Operators may preserve
separate system evidence without merging it into an unsupported claim.

Reports can contain complete synthetic prompts and responses. Export is explicit, local, refuses
overwrite, and must remain free of credentials and private data. Automated fake-provider and
MockTransport runs are `SIMULATED`; only an explicitly authorized local Ollama run is `LIVE`.
Neither mode proves physical performance, offline operation, subjective quality, or product
acceptance without maintainer review and the corresponding evidence record.

## Ubuntu live baseline procedure

Prerequisites are an already installed exact model artifact and running local Ollama. These
commands do not download a model or contact an external inference service.

```bash
uv lock --check
uv sync --frozen --dev --all-extras
uv run kosmos-benchmark --list-scenarios

REVISION="$(git rev-parse HEAD)"
MODEL="qwen3.5:4b-q4_K_M"
QUANTIZATION="Q4_K_M"
HARDWARE="Ryzen 5 5500; RTX 3050 6 GB; 16 GB RAM"

uv run kosmos-benchmark \
  --suite baseline \
  --mode model_only \
  --live \
  --model "$MODEL" \
  --quantization "$QUANTIZATION" \
  --software-revision "$REVISION" \
  --hardware "$HARDWARE" \
  --repetitions 3 \
  --warm-up-runs 1 \
  --output "benchmark-results/02b1-model-only-${REVISION}"

uv run kosmos-benchmark \
  --suite baseline \
  --mode kosmos_harness \
  --live \
  --model "$MODEL" \
  --quantization "$QUANTIZATION" \
  --software-revision "$REVISION" \
  --hardware "$HARDWARE" \
  --repetitions 3 \
  --warm-up-runs 1 \
  --output "benchmark-results/02b1-harness-${REVISION}"
```

Run the modes in both orders if order or residency bias is material. Preserve `ollama show`,
`ollama ps`, `nvidia-smi`, OS, driver, and available RAM evidence separately with timestamps. Stop
and record `unavailable` rather than changing the model, context, provider, or dataset silently.

## Stage 02B.2 handoff uncertainties

- Live Qwen adherence, argument accuracy, qualitative scores, and failure behavior are unavailable.
- Exact token accounting is provider-reported only; preflight remains character based.
- Sampler controls and prompt-version identifiers are absent from the inference request.
- Resource utilization and cold/warm model residency need external Ubuntu evidence.
- Dataset breadth and manual rubrics need maintainer review before defaults change.
- No evidence yet justifies routing, context allocation, effort, correction, or verification changes.

Stage 02B.2 must start from paired reviewed reports and must not interpret automated simulated tests
as a physical baseline.

## Stage 02B.3 routing overlay

Routing-evaluation overlay `1.0.0` references representative identifiers from dataset v1.1.0
without editing its prompts, existing graders, semantic version, or historical reports. The overlay
grades conversation, `calculate`, `count_items`, ambiguity, and unsupported routes plus inference
and correction counts. It never treats a route as authorization or execution evidence.

Automated fake-provider and MockTransport comparisons are simulated software evidence. A future
maintainer-run paired evaluation must use the same installed model artifact, context setting,
dataset, execution-order controls, and evidence labels before any default routing policy is changed.
Real Qwen schema adherence, correction value, latency overhead, target-hardware resource use, and
offline behavior remain pending.
