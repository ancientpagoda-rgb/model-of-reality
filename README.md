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

See [the architecture decision record](docs/decisions/0001-registry-and-compatibility-first.md), [the registry documentation](registry/README.md), and [the assessment workflow](docs/registry-workflow.md).

## Compatibility is evidence-based

A model is not considered scientifically compatible merely because it installs or exposes an API. The project uses distinct evidence levels:

`not_assessed`, `metadata_only`, `installable`, `interface_verified`, `data_exchange_verified`, `coupling_verified`, `scientifically_validated`, and `blocked`.

Each status must include its evidence, limitations, and assessment date.

## Assessment workflow

Install the command-line tool and run the tests:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest
mor-registry list
mor-registry validate
```

Create a report for an exact model version and environment, add evidence-backed checks, then derive the status:

```bash
mor-registry new-report cantera --version 3.2.0 --os Linux --architecture x86_64 --runtime "Python 3.11"
mor-registry add-check REPORT_ID --id metadata --category metadata --status passed --summary "Reviewed official source and documentation." --evidence "https://..."
mor-registry assess REPORT_ID
```

See [the complete workflow guide](docs/registry-workflow.md) and the [first reacting-flow experiment specification](experiments/001-methane-air-premixed-flame/README.md), including its [machine-readable exchange contract](experiments/001-methane-air-premixed-flame/contract.json). The command reports the actual report ID. A status is never granted by a manual label alone.

## Specification

[PRD v1.0 — Reconstructed Edition](docs/PRD-v1.0.md) is the working project specification. It is clearly labelled as reconstructed, not a verbatim recovery of the earlier draft. Changes require evidence, a documented ADR, and user approval.

## Project status

The registry schemas, assessment CLI, conservative status derivation, and linked metadata-only reports for Cantera, OpenFOAM Foundation Edition, and HELICS are in place. Runtime compatibility, data exchange, coupling, and scientific validation remain untested.
