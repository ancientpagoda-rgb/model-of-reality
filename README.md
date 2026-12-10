# Model of Reality

An extensible scientific integration platform for modeling, simulating, connecting, and validating representations of reality across scientific domains.

## Project principle

**Reuse established science. Build the missing connections.**

The project aims to connect established scientific models through explicit semantic interfaces, adapters, orchestration, and validation. It does not aim to replace mature scientific software or claim that every phenomenon can be represented by one universal simulation.

## Architecture boundary

The project keeps three layers distinct:

1. **Reality model** — entities, structures, processes, events, states, interactions, and constraints.
2. **Scientific representation** — mathematical and computational models that describe aspects of reality.
3. **Epistemic representation** — observations, experiments, evidence, theories, uncertainty, and provenance.

A change in scientific theory must not change the identity of the real-world entity being described.

## Current foundation

The first implementation stage focuses on:

- A machine-readable scientific model registry.
- Explicit compatibility states backed by test evidence.
- A compatibility test suite for metadata, interfaces, units, scales, exchange, and validation.
- Reproducible reports that distinguish installation success from scientific validation.

See [the architecture decision record](docs/decisions/0001-registry-and-compatibility-first.md) and [the registry documentation](registry/README.md).

## Compatibility is evidence-based

A model is not considered scientifically compatible merely because it installs or exposes an API. The project uses distinct evidence levels:

`not_assessed`, `metadata_only`, `installable`, `interface_verified`, `data_exchange_verified`, `coupling_verified`, `scientifically_validated`, and `blocked`.

Each status must include its evidence, limitations, and assessment date.

## Development

Python 3.11 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
```

## Specification

The original Product Requirements Document (PRD) v1.0 remains the project specification. It will be committed as `docs/PRD-v1.0.md` without edits when its complete original text is available for exact preservation. Proposed architectural changes must first be documented with evidence in an Architecture Decision Record (ADR).

## Project status

Early foundation stage. Registry schemas and compatibility checks are being established before scientific model integrations begin.
