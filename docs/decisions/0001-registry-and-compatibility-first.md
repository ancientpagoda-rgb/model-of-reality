# ADR 0001: Build the registry and compatibility suite first

- **Status:** Accepted
- **Date:** 2026-12-10
- **Decision owners:** Project owner

## Context

The project intends to connect established scientific software across domains. Integrating simulators before defining common metadata and compatibility evidence would create inconsistent adapters, unclear claims, and costly rework.

The original Product Requirements Document (PRD) v1.0 is the project specification. It must remain unchanged unless research demonstrates a reason to change the architecture.

## Decision

Build the scientific model registry and compatibility test suite before broad simulator integration.

The registry will describe each model, its scientific scope, interfaces, variables, units, scales, dependencies, license, platform support, benchmarks, limitations, provenance, and assessment evidence.

The compatibility suite will test distinct properties. It will not collapse installation, interface, data exchange, coupling, and scientific validation into one score.

## Required compatibility states

- `not_assessed`
- `metadata_only`
- `installable`
- `interface_verified`
- `data_exchange_verified`
- `coupling_verified`
- `scientifically_validated`
- `blocked`

A status must be supported by a dated report. The report must identify the checks that passed, failed, or were not run.

## Consequences

- Model records and test reports become reusable inputs for all later integrations.
- A model that installs successfully is not thereby declared scientifically valid.
- Compatibility claims must include evidence and limitations.
- Domain-specific semantics, units, coordinates, and time scales must be explicit.
- Research may propose amendments to the PRD, but the PRD itself is not changed by this ADR.

## Reconsideration criteria

Reconsider this decision only if documented research or implementation tests show that the registry-first sequence blocks a necessary architectural capability or creates a material technical risk.
