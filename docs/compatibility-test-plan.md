# Compatibility test plan

## Purpose

This plan defines evidence levels for evaluating candidate scientific software. It prevents a successful installation or a detected API from being mistaken for scientific compatibility.

## Assessment sequence

| Stage | Check group | Evidence required | What it does not prove |
|---|---|---|---|
| 0 | Metadata | Canonical source, version, documentation, declared domain | Installability or scientific quality |
| 1 | License | License text and relevant dependency notices reviewed | Legal advice or universal redistribution permission |
| 2 | Installation | Reproducible environment and successful install/build | Correct runtime behavior |
| 3 | Platform | OS, architecture, runtime, and hardware constraints recorded | Performance on all systems |
| 4 | Interface | API/CLI/file interface detected and exercised | Semantic compatibility |
| 5 | Schema | Inputs and outputs conform to declared data contracts | Correct physical meaning |
| 6 | Units | Dimensions and unit conversions checked | Correct model equations |
| 7 | Coordinates | Frames, axes, projections, and spatial mappings checked | Accurate spatial predictions |
| 8 | Time | Time origin, calendar, timestep, and synchronization semantics checked | Stable coupled execution |
| 9 | Exchange | Data passed through a controlled exchange fixture | Stable two-way coupling |
| 10 | Reproducibility | Version pins, seeds, environment, and replay behavior recorded | Determinism where not promised |
| 11 | Invariants | Applicable conservation and numerical sanity checks | Empirical validity |
| 12 | Benchmark | Results compared with documented reference data and tolerances | Validity outside benchmark scope |
| 13 | Coupling | Coupled run checked for stability, conservation, and error propagation | Universal compatibility with other models |

## Status assignment

Statuses are evidence thresholds, not quality scores:

- `not_assessed`: no assessment has been completed.
- `metadata_only`: source and basic metadata have been checked.
- `installable`: a documented environment can install or build the pinned version.
- `interface_verified`: at least one declared interface has been exercised.
- `data_exchange_verified`: a defined exchange contract has passed tests.
- `coupling_verified`: a specific coupled configuration has passed relevant technical checks.
- `scientifically_validated`: the model has passed stated scientific benchmarks for a defined scope and regime.
- `blocked`: an identified blocker prevents the intended assessment or integration.

A status applies to a specific model version, environment, interface, and use case. It must not be generalized beyond that scope.

## Required report fields

Every assessment report must record:
- Model ID and exact version or commit.
- Assessment date and environment.
- Each check, its category, status, and evidence.
- Failed and skipped checks.
- Resulting status and its rationale.
- Known limitations and validity regime.
- Reproduction instructions or machine-readable artifacts where possible.

## Safety and execution

Do not automatically download and execute arbitrary candidate code. Review source, license, build scripts, dependencies, and execution requirements first. Run untrusted software in an isolated environment with restricted permissions and network access.

## First implementation targets

The initial automated suite validates registry schemas and report schemas. Later checks will be added as independent test modules. Each new check must include fixtures and tests for both passing and failing cases.
