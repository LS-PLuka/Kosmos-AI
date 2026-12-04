# Stage 02B Implementation and Architecture Review

## Decision and evidence boundary

The Stage 02B implementation review found a coherent, provider-independent modular monolith and no
confirmed defect in deterministic authorization or tool execution that warrants changing runtime
behavior in this review. Implementation readiness is sufficient for Stage 03 work to begin once
the maintainer accepts the documented boundaries. Stage 02B is not fully accepted: target Ubuntu
live-model, hardware/resource, offline, subjective, and maintainer evidence remains outstanding.
This record does not waive the Stage 02B or Stage 02 voice validation gates.

The reviewed branch is `feature/intelligence-engineering`. The accepted ADRs 0001–0006 govern the
Core harness, context trust, optional structured inference, deterministic tool execution, effort,
and evaluation evidence. Current automated evidence is controlled software evidence only.

## Acceptance matrix

| Stage | Review result | Evidence and remaining gate |
| --- | --- | --- |
| 02B.1 Baseline | Implemented; historically reproducible | PT-BR v1.1/v1.2 pair and both benchmark modes exist. Archived revision `c2ee76e` ran scenario listing and its baseline/report test files (16 passed). Live Qwen remains pending. |
| 02B.2 Context | Implemented; automatic checks pass | Trusted instructions and required current context are retained; complete old turns may be omitted. Token preflight is an estimate, not an exact model tokenizer. |
| 02B.3 Structured output and routing | Implemented; automatic checks pass | Bounded schema validation, correction, and routing exist. Routing is opt-in at the Core API and is not enabled by the interactive CLI. Live route quality remains unmeasured. |
| 02B.4 Tool reliability | Implemented; automatic checks pass | Selection intersects registration, caller selection, route relevance, authorization, and PURE risk. Correction is bounded and pre-execution; repeated operations are stopped within a turn. Effectful tools and cross-turn idempotency are not provided. |
| 02B.5 Effort strategies | Partially operational | Thinking, tool availability, inference/tool ceilings, deadline, context policy, and streaming policy affect execution. Planning, retrieval readiness, and verification labels in `EffortStrategy` are descriptive evidence; they do not implement planners, retrieval, or an independent verification pass. CPU/RAM/GPU/VRAM quotas are not enforced. |
| 02B.6 Observability and recovery | Partially operational | Complete `generate()` turns and terminated `stream()` turns expose privacy-safe `ExecutionTrace` evidence with session/turn correlation, inference duration, outcome, stop reason, and failure class. Live provider behavior and target-host validation remain pending. |
| 02B.7 Evals and comparisons | Implemented; automatic checks pass | Versioned dataset, deterministic and manual graders, schema-v2 reports, paired simulated modes, shared effort probes, and historical common-case procedure exist. No live comparative measurements were produced. |
| 02B.8 Architecture validation | Review completed; acceptance pending | Integrated paths and boundaries were inspected and the original 02B.1 revision was exercised. Ubuntu live-model, offline, target-resource, manual personality, and maintainer acceptance gates remain open. |

## Execution paths reviewed

- The interactive CLI validates installed local Ollama state, creates one registry and Core
  orchestrator, selects tool mode or streaming, and closes its provider/session. Tool turns call
  `CoreOrchestrator.generate`; no-tools turns use `CoreOrchestrator.stream`.
- Core creates trusted system guidance, selects bounded conversation context, applies serialized
  character and conservative estimated-token budgets with response reserves, then calls the
  provider contract. Required content overflow is a controlled stop.
- Optional structured classification uses a specialized internal context and returns an
  untrusted route. Tool definitions are independently filtered and intersected with authorization
  before the provider sees them. `ToolExecutor` validates again; only its `ToolResult` is execution
  evidence.
- Routing and tool continuation share the effort inference ceiling and outer `asyncio.timeout`
  deadline. Corrections are bounded. Provider and tool calls are not automatically retried; task
  cancellation propagates. Conversation updates are committed only after complete responses, and
  stream close/failure discards unconfirmed partial content.
- Voice orchestration uses public Core/session/provider boundaries; it does not establish a second
  authorization path. Structured tools remain non-streaming.
- Benchmark mode differences are intentional: model-only sends no Kosmos system prompt, performs
  no Kosmos context fitting, and never executes proposals; harness mode uses the existing Core
  path. Historical reports remain schema-v2 readable as data, but there is no automatic
  cross-revision report comparator. Compare shared case IDs and normalize manually.

## Findings by severity

### High

None found in the reviewed deterministic authorization, argument validation, or tool execution
paths. Automated tests do not establish real-model resistance to prompt injection.

### Medium

- Streaming trace coverage adds regression cases for completion and interrupted consumption.
  Provider failure, timeout, and cancellation terminate with typed trace status on the same public
  stream object. Traces are available after termination via `OrchestrationStream.trace`; the
  interactive CLI can consume them without changing incremental output or cancellation semantics.
- Resource policy language in architecture documents describes CPU/GPU/memory bounds that Stage
  02B does not enforce. Current runtime applies inference, tool, context, and time ceilings; host
  resource samples are unavailable. Stage 03 must not depend on nonexistent hardware quotas.
- Strategy fields for planning, retrieval, and verification describe readiness or current behavior;
  only bounded tool-loop/direct-response behavior is executed. Do not treat these fields as an
  implemented planner, retriever, or second-pass verifier.
- The report format preserves per-run provenance, but comparisons across historical software
  revisions are a documented manual process rather than a checked report-pairing command.

### Low

- Token utilization is based on a conservative estimate; provider-reported prompt tokens are
  separate and available only after inference. Sampler seed/temperature controls remain absent.
- The current built-in tool set is pure and small. Cross-turn idempotency and effectful-tool
  uncertain-outcome policies have not been exercised because such tools are out of scope.

## Ubuntu live-validation checklist

Stage 02B.8.R closes the implementation gap only. The prior **837-test** baseline reconciles to
**842 passing tests** in the validated working tree. Focused streaming/orchestration coverage passed
121 tests. This automated evidence does not close any live-model, target-host, offline, subjective,
physical, or maintainer acceptance gate.

Run only with the exact model already installed in local Ollama. Do not pull models or use external
inference. Record actual model digest, quantization, context, revision, dependency versions, OS,
hardware, driver, and cold/warm state. Use at least three measured repetitions and one warm-up for
paired baseline and harness runs; keep manual review separate.

```bash
uv lock --check
uv sync --frozen --dev --all-extras
uv run kosmos-benchmark --list-scenarios
REVISION="$(git rev-parse HEAD)"
MODEL="<installed-model-id>"
QUANTIZATION="<observed-quantization>"
HARDWARE="<observed-CPU-GPU-VRAM-RAM>"

uv run kosmos-benchmark --suite baseline --mode model_only --live --model "$MODEL" \
  --quantization "$QUANTIZATION" --hardware "$HARDWARE" \
  --repetitions 3 --warm-up-runs 1 --software-revision "$REVISION" \
  --output "benchmark-results/02b8-model-only-${REVISION}"
uv run kosmos-benchmark --suite baseline --mode kosmos_harness --live --model "$MODEL" \
  --quantization "$QUANTIZATION" --hardware "$HARDWARE" \
  --repetitions 3 --warm-up-runs 1 --software-revision "$REVISION" \
  --output "benchmark-results/02b8-harness-${REVISION}"
uv run kosmos-benchmark --suite performance --efforts instant low medium high --live \
  --model "$MODEL" --quantization "$QUANTIZATION" --hardware "$HARDWARE" \
  --repetitions 3 --warm-up-runs 1 --software-revision "$REVISION" \
  --output "benchmark-results/02b8-effort-${REVISION}"
ollama show "$MODEL"
ollama ps
nvidia-smi
```

Acceptance requires paired reports with matching installed artifact, context, common case IDs,
dataset and configuration provenance; explicit evidence mode; successful review of deterministic
security and tool outcomes; separate PT-BR manual review; and measured or explicitly unavailable
TTFT, throughput, latency, tokens, host resources, and offline state. Stage 03 implementation
readiness does not close these Stage 02B or Stage 02 gates. The maintainer decides milestone
acceptance after reviewing this record and any required live evidence.
