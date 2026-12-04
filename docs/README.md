# Documentation Map

This index defines where current Kosmos documentation is authoritative. A document can describe
implemented behavior, approved future scope, a proposal, or historical evidence; those states are
not interchangeable.

## Canonical sources

| Subject | Canonical source | Responsibility |
| --- | --- | --- |
| Product direction | [Product Vision](architecture/VISION.md) | Long-term identity, principles, experience, and permanent boundaries |
| Delivery order | [Official Roadmap](architecture/ROADMAP.md) | Stages, dependencies, deliverables, acceptance criteria, and deferrals |
| Current evidence | [Implementation Status](architecture/IMPLEMENTATION-STATUS.md) | Implemented, integrated, validated, reported, pending, and planned states |
| System architecture | [Architecture Overview](architecture/README.md) | Modular-monolith boundaries, dependency direction, and specification index |
| Intelligence design | [Intelligence Architecture](architecture/INTELLIGENCE-ARCHITECTURE.md) | Harness, providers, structured inference, tools, effort, and orchestration |
| Capability scope | [Capabilities Roadmap](architecture/CAPABILITIES-ROADMAP.md) | Approved capabilities and stage traceability |
| Validation evidence | [Development Guide](development/README.md) | Reproducible checks and links to evidence procedures and closure records |
| Decisions | [Architecture Decision Records](architecture/decisions/README.md) | Accepted cross-cutting decisions and unresolved selections |

README summaries and agent instructions link to these sources instead of redefining them. When
status text conflicts, implementation and test evidence take precedence, followed by
Implementation Status and the Official Roadmap. Historical reports remain evidence of the state
recorded at their date; later indexes must not silently rewrite them.

## Architecture

The [Architecture Overview](architecture/README.md) indexes the product, intelligence, context,
memory, security, agent, skill, MCP, voice, and implemented Core specifications. Architectural
decision records capture rationale without duplicating those specifications.

## Development and validation

The [Development Guide](development/README.md) indexes deterministic checks, Core and voice
benchmark procedures, Ubuntu validation, physical audio validation, model evaluation, the Voice
Foundation Closure, and the Stage 02B implementation review. Files in `docs/development` are
procedures or evidence records; they do not by themselves promote a capability to validated status.

## Branding

The [Branding Index](branding/README.md) covers approved identity, QML, overlay, licensing, and
validation artifacts. Files under `branding/history` and `branding/validation-logs` are preserved
historical evidence. The approved manifest and protected asset paths remain authoritative for
integrity; architecture consolidation does not modify them.

## Legal

`LICENSE.md` is the software license. `THIRD_PARTY_NOTICES.md` records incorporated components.
The documents under `docs/legal` are proposals, not granted rights or completed legal decisions.
Trademark policy, software licensing, and third-party asset rights remain separate concerns.

## Documentation change rules

- Use English for technical documentation; maintainer-facing delivery reports may use Brazilian
  Portuguese.
- Label planned, implemented, simulated, physically validated, approved, and deferred states
  explicitly.
- Put stage sequencing only in the Official Roadmap and current evidence only in Implementation
  Status; link rather than copy detailed status elsewhere.
- Put specifications in subject documents and rationale in ADRs. ADRs reference specifications
  and do not become substitute specifications.
- Preserve historical evidence. Add a superseding record or index note instead of altering what a
  historical report claimed at the time.
- Validate relative links and `git diff --check` for every documentation change.
