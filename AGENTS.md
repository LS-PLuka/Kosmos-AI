# AI Agent Engineering Guide

## Authority and canonical sources

Follow explicit user instructions first, then this guide. Read relevant code and documentation
before editing, preserve unrelated work, and do not advance the roadmap without explicit scope.

Use the [Documentation Map](docs/README.md) to resolve ownership. In particular:

- [Implementation Status](docs/architecture/IMPLEMENTATION-STATUS.md) owns current evidence;
- [Official Roadmap](docs/architecture/ROADMAP.md) owns stages and acceptance gates;
- [Architecture Overview](docs/architecture/README.md) owns system boundaries and specifications;
- [Product Vision](docs/architecture/VISION.md) owns long-term direction; and
- [Development Guide](docs/development/README.md) owns checks and evidence procedures.

Do not promote planned, simulated, observed, or deferred behavior to implemented, physically
validated, offline-validated, or product-approved status. Stage 01 and implemented Stage 02 are
integrated, but their documented real-model and physical validation remains pending. Stage 02B is
approved future work. Stage 03B is planned for the independent Agents-PedroLuka project; Stage 04,
not 03B, implements the Kosmos integration.

## Engineering boundaries

- Keep Kosmos a modular monolith. Prefer simple, cohesive, incremental code; KISS and YAGNI take
  precedence over speculative layers, services, interfaces, and dependencies.
- Apply SOLID, Clean Architecture, Ports and Adapters, composition, and DDD only where they solve a
  concrete problem. Preserve inward dependency direction and avoid circular dependencies.
- Keep business behavior independent of frameworks and presentation. Isolate external providers
  and operating-system integrations where substitution, security, or testing requires it.
- Use the existing domains defined in the Architecture Overview. Add internal `domain`,
  `application`, `infrastructure`, or `presentation` directories only when behavior needs them.
- The AI interprets intent; deterministic software validates authorization and arguments, executes
  operations, records evidence, and performs exact calculations and state checks.
- Preserve provider independence. Qwen and Ollama are replaceable components; model identifiers do
  not belong in business rules. Never silently select an external provider or transmit local data.
- No model, memory, document, tool output, MCP server, or external agent grants authority. Keep
  intent, authentication, authorization, execution, and verification separate.

## Language and Python quality

Use English for code, identifiers, paths, comments, tests, technical documentation, branches,
issues, pull requests, and commits. Approved historical Portuguese branding artifacts are the
current exception. Design future user-facing interfaces for internationalization.

Target Python 3.12 with the `src` layout and uv. Do not hand-edit `uv.lock`. Follow the project Ruff
configuration: PEP 8, four spaces, double quotes, UTF-8, LF, final newlines, grouped imports, and a
100-character line limit. Prefer clear names, cohesive functions, guard clauses where helpful,
modern annotations for public contracts, specific exception handling, and comments that explain
decisions rather than narrate code.

Write focused, deterministic Pytest tests for behavior and regressions. Tests must not require a
GPU, Ollama, models, credentials, audio hardware, or external services. Review responsibility,
complexity, duplication, coupling, dependency direction, security, and maintainability in addition
to automated formatting.

## Security, privacy, dependencies, and platforms

- Default to local processing, least privilege, denial without authorization, bounded resources,
  visible effects, cancellation, and privacy-preserving logs.
- Validate untrusted input, constrain targets, isolate credentials, and require explicit approval
  for sensitive actions. Never commit secrets, private data, recordings, or local databases.
- Do not give an LLM unrestricted shell, operating-system, credential, or infrastructure access.
- Add a dependency only for a current approved requirement after direct and relevant transitive or
  model licensing review. Update `THIRD_PARTY_NOTICES.md` and regenerate the lockfile through uv.
- Kosmos core usefulness must not require paid APIs, subscriptions, credits, or silent fallbacks.
- Ubuntu is the primary runtime; Windows supports portable development. Maintain one portable
  implementation and isolate only real OS differences. Real inference and physical validation stay
  separate from the automated suite.
- Kosmos is source-available under PolyForm Noncommercial 1.0.0, not OSI open source. Do not modify
  the license, conflate it with asset or trademark rights, or invent ownership.

## Protected artifacts

Treat `assets/branding`, `tools/motion-lab`, `docs/branding`, and `approved-manifest.json` as approved
artifacts. Do not regenerate, recolor, optimize, move, or rewrite them without explicit scope and
SHA-256 integrity validation. GIF and WebP files are reference artifacts, not the planned renderer.
Preserve historical validation and closure reports; supersede through new records or indexes rather
than silently rewriting prior evidence.

## Change and validation discipline

Inspect repository status before editing. Keep changes within scope, synchronize documentation with
behavior, and never describe proposals as available. Do not install tools, models, or runtime
technologies or modify remotes without authorization. For relevant implementation changes run:

```bash
uv lock --check
uv sync --frozen --dev
uv run ruff check .
uv run ruff format --check .
uv run pytest
git diff --check
```

For documentation-only changes, validate the complete documentation inventory, canonical
responsibilities, stage dependencies, relative links, protected paths, source/dependency scope, and
`git diff --check`; do not run expensive runtime checks without a relevant reason. Report every
check that was not run.

## Git governance

Use GitFlow with permanent `main` and `develop` and short-lived `feature/*`, `fix/*`, `hotfix/*`,
`release/*`, `docs/*`, `refactor/*`, or `chore/*` branches. Integrate through pull requests with
merge commits; do not squash or rebase merges. Never force-push permanent branches, rewrite
published history, disable protections, or create releases or tags without delivered versions.

Commits, pushes, pull requests, merges, rebases, tags, releases, branch deletion, and other Git
mutations are maintainer-only. Agents may inspect status and ancestry but must not perform them.
Use English Conventional Commits and Semantic Versioning when the maintainer requests a commit.

## Knowledge Transfer and Maintainer Understanding

Every implementation must include a concise but technically meaningful knowledge-transfer report in Brazilian Portuguese.

The maintainer has a software engineering background primarily in Java, Spring Boot, backend development, and software architecture, with limited Python-specific experience.

The purpose of this requirement is to ensure that AI-assisted implementation contributes to the maintainer's technical understanding and long-term ownership of the project.

For every completed implementation stage, explain:

1. **What was implemented:** functionality, responsibilities, and observable behavior.
2. **Why it was implemented:** engineering problems, requirements, and architectural motivation.
3. **How it works:** execution flow, component interactions, inputs, outputs, and state transitions.
4. **Architectural decisions:** selected patterns, alternatives, trade-offs, and dependency boundaries.
5. **Source code walkthrough:** relevant files, classes, functions, interfaces, and their responsibilities.
6. **Python-specific concepts:** explain relevant language features, asynchronous behavior, typing, protocols, dataclasses, decorators, and resource management when applicable.
7. **Practical example:** demonstrate how the implementation behaves in a realistic Kosmos interaction.
8. **Testing rationale:** explain what the relevant tests validate and why those guarantees matter.
9. **Limitations:** distinguish implemented behavior, architectural foundations, deferred capabilities, and unresolved risks.
10. **Recommended reading order:** identify the most important source files and symbols the maintainer should inspect.

When helpful, use comparisons with Java and Spring Boot to explain Python concepts and architectural mechanisms. Do not force inaccurate equivalences.

Focus on understanding rather than syntax memorization. Avoid unnecessary introductory programming lessons, exhaustive line-by-line explanations, and repetitive documentation.

Explain actual implementation behavior rather than intended behavior alone. Reference concrete source files and symbols, and never fabricate execution evidence.

The knowledge-transfer report complements the existing technical report, validation requirements, and maintainer review process. It does not replace them.

The maintainer must retain ownership of architectural decisions, implementation approval, and repository operations.
