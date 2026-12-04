# Development Guide

## Requirements

- Git
- uv
- Python 3.12, managed by uv when desired

Install uv using the [official instructions](https://docs.astral.sh/uv/getting-started/installation/).
Then prepare the repository:

```bash
uv python install 3.12
uv sync --frozen --dev
```

`uv.lock` is authoritative for reproducible development and CI environments. Use `uv lock` only
when project dependencies intentionally change and include the resulting lockfile in review.

## Checks

```bash
uv lock --check
uv sync --frozen --dev
uv run ruff check .
uv run ruff format --check .
uv run pytest
git diff --check
```

Documentation-only changes run link, scope, and whitespace validation and avoid expensive runtime
checks unless behavior or evidence changed. The canonical current baseline and evidence vocabulary
are in [Implementation Status](../architecture/IMPLEMENTATION-STATUS.md).

Use `uv run ruff format .` to apply formatting. Ruff is configured for Python 3.12 and a
100-character line length. Pytest discovers tests under `tests` and treats unknown configuration or
markers as errors.

## Code quality and readability

Formatting is the baseline, not the complete review. For each changed Python file:

- use four spaces and never tabs; keep UTF-8, LF line endings, and a final newline;
- use double quotes and natural line breaks within the configured 100-character limit;
- group standard-library, third-party, and Kosmos imports, removing unused and wildcard imports;
- choose specific English names and preserve public contracts unless a change is approved;
- type public parameters, returns, and concrete boundaries with modern Python 3.12 syntax;
- keep functions and classes cohesive, nesting low, side effects visible, and exception handling
  specific;
- extract helpers only when they improve comprehension or reuse;
- explain only decisions, constraints, security, and non-obvious trade-offs in English comments or
  docstrings; and
- inspect responsibility, complexity, duplication, coupling, dependency direction, and
  maintainability after automated checks pass.

Tests receive the same review. Use descriptive names, focused fixtures, clear assertions, and
deterministic inputs. Arrange, Act, Assert separation is useful when it clarifies a scenario, but
should not add ceremonial comments. Automated tests must not depend on a GPU, Ollama, installed
models, credentials, network services, or corporate infrastructure.

## Cross-platform workflow

Ubuntu is the primary execution environment. Windows supports development and isolated testing for
portable behavior. Prefer fakes for internal contracts, mocks or simulated HTTP transports for
external integrations, and platform adapters only when actual operating-system differences exist.
Do not maintain separate complete implementations. Real local-model inference tests are manual or
integration-specific and remain outside the deterministic automated suite.

Stage 01.2 provider tests use HTTPX `MockTransport` and custom asynchronous byte streams. They
exercise complete responses, incremental NDJSON delivery, transport failures, cancellation,
resource release, and local-endpoint constraints without requiring Ollama, a GPU, or a model.

Stage 01.7 development CLI usage, local configuration, commands, and Ubuntu validation steps are
documented in [Development CLI](development-cli.md).

Stage 01.8 benchmark architecture, suites, evidence rules, metrics, and reports are documented in
[Model Benchmark and Validation](model-benchmark.md). The maintainer procedure and promotion
checklist are in [Ubuntu Core Engine Validation](ubuntu-validation.md). Automated benchmark tests
use fake providers and HTTPX `MockTransport`; they never require Ollama, a GPU, or a model.

Stage 02.8 voice benchmark modes, suites, metrics, and evidence boundaries are documented in
[Voice Benchmark and Validation](voice-benchmark.md). Candidate research and the equal listening
corpus are in [Voice Model Evaluation](voice-model-evaluation.md), with the local manifest shape in
[`voice-evaluation-manifest.example.json`](voice-evaluation-manifest.example.json). The ordered
Ubuntu procedure and
separate implementation, physical, and product acceptance gates are in the
[Stage 02 Physical Voice Validation Checklist](voice-validation-checklist.md). Automated voice
benchmark tests use synthetic scalar evidence and never open audio hardware or load a model.
The [Voice Foundation Closure](voice-foundation-closure.md) records the initial supported scope,
Stage 02.8.C evidence reconciliation, explicit deferrals, and concise resume checklist.

Stage 02B evaluation categories, PT-BR datasets, graders, comparative experiments, metrics, and
privacy-preserving traces are specified in
[Evaluation and Observability](../architecture/EVALUATION-AND-OBSERVABILITY.md). Existing Core and
voice benchmark documents remain authoritative for their implemented infrastructure and evidence
procedures.
The implemented Stage 02B.1 audit, dataset, comparative modes, evidence limits, and Ubuntu commands
are in [Intelligence Audit and Baseline](intelligence-baseline.md).
The Stage 02B.8 integrated implementation review, findings, acceptance matrix, historical baseline
check, and Ubuntu live-validation checklist are in
[Stage 02B Implementation and Architecture Review](stage-02b-closure.md).

## Package layout

Importable code lives under `src/kosmos`. Unit tests belong in `tests/unit`; tests exercising real
boundaries belong in `tests/integration`, and reusable test doubles belong in `tests/fakes`. Do not
add `__init__.py` files merely to populate planned domain directories. Stage 01.1 asynchronous
contract tests use `asyncio.run`, so no asynchronous Pytest plugin is required.

## Motion Lab

The approved visual prototype is self-contained. Open `tools/motion-lab/index.html`, or from the
repository root run `python -m http.server 8765 --bind 127.0.0.1` with a working Python interpreter
and visit `http://localhost:8765/tools/motion-lab/`. Optional regression dependencies are described
in `docs/branding/PACKAGE-README.pt-BR.md`; they are not project dependencies.
