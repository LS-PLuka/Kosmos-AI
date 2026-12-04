# Effort Levels

## Purpose

Effort is a trusted Kosmos execution policy, not a model permission and not an Ollama or Qwen
setting. It coordinates thinking, structured tool availability, inference and proposal limits, a
total deadline, and textual streaming. The caller selects the level explicitly; `LOW` is the
configurable default.

Thinking is only the provider-facing boolean control. Effort adds deterministic software limits
around provider work. No user message or model response can change a policy during a turn.

## Effective strategies

Each turn resolves an immutable `EffortStrategy` from the selected policy and the configured
orchestration context budget. The strategy is an observable coordination decision, not a model
claim: it records planning shape, routing request state, retrieval readiness, verification mode,
context and response budgets, correction limits, deadline, streaming, and the shared inference
budget scope. The strategy is included in `OrchestrationMetrics` and benchmark JSON reports.

The current strategies deliberately preserve the functional defaults:

| Level | Planning | Routing | Retrieval | Verification | Shared inference budget |
| --- | --- | --- | --- | --- | --- |
| `INSTANT` | direct response | not requested | not implemented | provider response | one turn |
| `LOW` | direct response or bounded tool loop | not requested unless opted in | not implemented | provider response or deterministic tool results | one turn |
| `MEDIUM` | direct response or bounded tool loop | not requested unless opted in | not implemented | provider response or deterministic tool results | one turn |
| `HIGH` | direct response or bounded tool loop | not requested unless opted in | not implemented | provider response or deterministic tool results | one turn |

Routing, generation, tool-result continuation, and future correction/verification operations
consume the same turn-scoped inference count. An optional routing request receives only the
remaining count; it cannot reserve an additional budget. Context budgets are the active
`OrchestrationContextPolicy` values and are reported with the strategy, so effort does not
silently change context selection or authorization.

## Provisional defaults

| Level | Thinking | Tools | Inferences | Tool proposals | Deadline | Streaming |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `INSTANT` | disabled | disabled | 1 | 0 | 30 s | available |
| `LOW` | disabled | enabled | 3 | 2 | 60 s | textual only |
| `MEDIUM` | enabled | enabled | 5 | 4 | 120 s | textual only |
| `HIGH` | enabled | enabled | 8 | 8 | 240 s | textual only |

`INSTANT` targets greetings and direct explanations. `LOW` targets simple requests and pure
deterministic operations. `MEDIUM` supports bounded multi-step reasoning. `HIGH` provides larger
local reasoning and tool budgets, but does not activate web access, external providers, delegation,
or stronger authority.

R4 does not change these defaults, enable thinking for `LOW`, escalate effort, retry inference, or
increase any limit. Turn-scoped guidance reports the effective state to the model: `INSTANT`
explicitly says tools are disabled, while enabled levels name only tools that survived selection
and authorization. `MEDIUM` and `HIGH` both enable the same provider-facing thinking boolean; their
bounded budgets differ, but no stronger internal thinking intensity is claimed.

`EXPERT` and `AUTO` are recognized reserved values. They raise an explicit
`UnsupportedEffortLevelError`; neither silently falls back to High. Expert delegation and automatic
classification remain future work.

Stage 02B keeps these functional defaults while evaluating broader strategies: context depth,
response reservation, thinking, planning, future retrieval eligibility, inference count, tool
proposals, verification, latency, and CPU/GPU/RAM budgets. Changes require versioned comparative
evidence rather than intuition. `AUTO` cannot become an implicit permission escalation or silent
provider selector, and `EXPERT` cannot imply external delegation without its own authorization.

## Validation and configuration

`EffortPolicy` is immutable. It rejects booleans used as integers, negative or unlimited counts,
non-finite or non-positive deadlines, and contradictory tool settings. Trusted application code
may inject a complete mapping of policies. Policies do not come from prompts, tool results, files,
environment variables, or model output.

Tool authorization is a separate intersection of registered, selected, explicitly allowed, and
`PURE` definitions. Increasing effort never expands that intersection. Defaults are provisional
engineering hypotheses; Stage 02B comparative evaluation must measure real latency and quality
before calibration.

Evaluation follows [Evaluation and Observability](EVALUATION-AND-OBSERVABILITY.md). A report must
record the exact effort policy and distinguish improvements caused by additional inference from
those caused by context, routing, tools, or verification.
