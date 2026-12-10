# Model of Reality
## Product Requirements Document (PRD)
### Version 1.0 — Reconstructed Edition
### Date: 10 December 2026

> **Document status:** Reconstructed from the project decisions and requirements recorded during the initial design discussions. This is a faithful working reconstruction, not a verbatim copy of the original PRD. It is the baseline specification for implementation until the project owner approves a revision.

---

## 1. Purpose

Model of Reality is an extensible scientific integration platform. Its purpose is to describe reality through a structured ontology and to connect, orchestrate, compare, and validate existing scientific models that represent different parts and scales of reality.

The project must reuse established scientific software wherever suitable. It must build the missing connections between these systems rather than replace mature simulation engines without a clear technical reason.

The platform must support both:

- **Conceptual exploration:** navigate entities, processes, relationships, models, evidence, and assumptions.
- **Computational exploration:** configure and run simulations, exchange state between models, compare results, and test hypotheses.

The long-term scope spans physical, chemical, biological, cognitive, planetary, ecological, and social systems. This scope is a direction for extensible architecture. It is not a claim that every phenomenon can be simulated exactly or that one computational model can represent all reality.

## 2. Guiding principles

1. Model reality as the subject. Do not confuse reality with a human description of reality.
2. Keep the reality model, scientific representations, and epistemic records distinct.
3. Reuse established science and mature software when suitable.
4. Build explicit connections between models. Do not assume that shared file formats or APIs imply shared meaning.
5. Use domain-appropriate models, methods, scales, and approximations.
6. Record assumptions, uncertainty, validity regimes, limitations, and provenance.
7. Treat compatibility as evidence, not as an unsupported score.
8. Validate mathematical consistency, software implementation, and empirical adequacy separately.
9. Keep the architecture extensible. Do not design it around the first integrated simulator.
10. Prefer working vertical slices over speculative abstractions and premature complexity.

## 3. Conceptual architecture

The platform shall distinguish three primary layers.

### 3.1 Reality model

The reality model represents the subject being studied. It contains concepts such as:

- Entities and objects.
- Structures and compositions.
- Properties and states.
- Processes, events, and transformations.
- Interactions and constraints.
- Spatial and temporal relations.
- Energy, matter, and information transfers.
- Causal, dependent, and emergent relations.

The reality model is not a list of scientific theories. A real-world entity retains its identity when the scientific theory used to describe it changes.

### 3.2 Scientific representation

This layer contains mathematical and computational representations of reality. Examples include equations, numerical methods, scientific models, simulators, and coupled model systems.

Each representation must state what it represents, its assumptions, its inputs and outputs, its validity regime, its scales, its numerical method, and its known limitations.

Multiple representations may describe the same entity or process. They may be complementary, overlapping, or incompatible for a given use.

### 3.3 Epistemic representation

This layer records how claims about reality are supported and evaluated. It includes:

- Observations and measurements.
- Experiments and experimental conditions.
- Evidence and references.
- Scientific theories and hypotheses.
- Uncertainty and confidence.
- Model-to-observation comparisons.
- Provenance and reproducibility records.
- Validation results and known disagreements.

A new observation or theory must not silently rewrite the reality model. It changes the epistemic record and may motivate a reviewed change to a scientific representation.

## 4. System objectives

The platform shall:

1. Provide a machine-readable ontology for describing reality and scientific concepts.
2. Maintain a registry of scientific models and software projects.
3. Describe model capabilities, interfaces, variables, units, scales, dependencies, and limitations.
4. Evaluate candidate models for a stated use case.
5. Provide adapters that translate between model interfaces and shared contracts.
6. Orchestrate independent simulators and support one-way and feedback coupling.
7. Validate model interfaces, numerical behavior, coupling behavior, and scientific results.
8. Record observations, evidence, uncertainty, assumptions, and provenance.
9. Provide tools to explore relationships and simulation results.
10. Support reproducible experiments and replaceable implementations.

## 5. Scope and non-goals

### 5.1 In scope

- Reality ontology and semantic relationships.
- Scientific model and software registry.
- Candidate discovery and evaluation.
- Compatibility and integration testing.
- Adapter framework.
- Simulation orchestration.
- Data and state exchange.
- Unit and dimensional analysis.
- Spatial and temporal mapping.
- Validation and benchmark management.
- Evidence and provenance records.
- Conceptual and simulation exploration interfaces.

### 5.2 Not an initial goal

The first versions shall not attempt to:

- Reimplement every scientific simulator.
- Integrate the entire open-source scientific ecosystem.
- Simulate every particle or process in the universe.
- Claim one theory or one numerical method explains every domain.
- Build a giant graphical interface before the core data and validation architecture works.
- Build a software marketplace.
- Launch distributed supercomputer orchestration before basic integrations are reliable.
- Autonomously download and execute arbitrary third-party repositories.
- Include many shallow integrations without validated use cases.

## 6. Ontology requirements

The ontology shall be extensible. Its initial categories shall include:

- Spatial.
- Temporal.
- Physical.
- Chemical.
- Biological.
- Cognitive.
- Social.
- Abstract.
- Dynamic.
- Informational.

The ontology shall support relationships including:

- Composition and decomposition.
- Containment and location.
- Temporal ordering.
- Causation and correlation.
- Interaction and dependence.
- Transformation.
- Regulation.
- Energy, matter, and information transfer.
- Emergence.

Ontology nodes shall be able to describe semantic purpose, parent and child concepts, properties, states, processes, compatible representations, required and produced data, relevant scales, constraints, and links to evidence.

The initial taxonomy is a starting point, not a final fixed classification. It must be possible to extend it without rewriting the core.

## 7. Scientific model registry

The registry is a central project component and shall be built before broad simulator integration.

Each registry record shall support:

- Stable unique identifier.
- Name and scientific domain.
- Purpose and capability description.
- Canonical repository, project website, and documentation URLs.
- License and relevant dependency-license information.
- Programming languages and runtime requirements.
- Supported operating systems, architectures, and hardware.
- Version, release, and commit information.
- Interfaces, APIs, standards, and supported file formats.
- Inputs, outputs, state variables, parameters, data types, and units.
- Spatial and temporal scales.
- Coordinate systems and time conventions.
- Numerical methods and relevant accuracy characteristics.
- Dependencies and external requirements.
- Validation benchmarks and references.
- Assumptions and known limitations.
- Maintenance status and dated evidence.
- Compatibility status and links to test reports.

Unknown information must be recorded as unknown or unverified. It must not be guessed.

Candidate software is not automatically an approved integration. Discovery, analysis, eligibility review, and integration are separate states.

## 8. Compatibility framework

Compatibility shall be assessed in stages. A single arbitrary score is not sufficient.

The initial compatibility states are:

- `not_assessed`
- `metadata_only`
- `installable`
- `interface_verified`
- `data_exchange_verified`
- `coupling_verified`
- `scientifically_validated`
- `blocked`

Each state must be supported by dated evidence and scoped to a specific software version, environment, interface, configuration, and intended use.

The suite shall eventually test:

1. Repository and metadata verification.
2. License and dependency-license review.
3. Runtime and dependency installation.
4. Platform and hardware support.
5. API and interface detection.
6. Input and output schema validation.
7. Units and dimensional analysis.
8. Coordinate systems, reference frames, grids, and meshes.
9. Time steps, calendars, time origins, and synchronization.
10. Serialization and data transport.
11. Deterministic replay and reproducibility where promised.
12. Numerical and physical invariants.
13. Benchmark validation against documented reference results.
14. Cross-model data exchange.
15. Coupling stability, conservation, and error propagation where applicable.

A successful installation does not prove that an interface works. A working interface does not prove that data have compatible meanings. Successful data exchange does not prove stable coupling. Stable coupling does not by itself prove scientific validity.

## 9. Adapter framework

Each adapter shall define a clear boundary between an upstream model and the platform's shared contracts.

Adapters shall support, where relevant:

- Initialization and configuration.
- Input and output mapping.
- Unit conversion.
- Coordinate and reference-frame conversion.
- Data type and layout conversion.
- Time-step translation and synchronization.
- State exchange.
- Serialization and transport.
- Lifecycle management.
- Error translation and recovery.
- Provenance and version metadata.
- Cleanup and resource release.

Adapters must not silently alter upstream source. Generated or project-owned adapter code must remain distinguishable from upstream code.

## 10. Integration and orchestration

The platform shall support independent scientific models and multiple integration strategies. Candidate strategies include:

- Native package dependency.
- Direct or dynamic library linking.
- Language bindings and foreign-function interfaces.
- WebAssembly.
- RPC.
- Subprocess execution.
- Service interfaces.
- Generated wrappers and adapters.
- Source-level integration where technically and legally suitable.

The orchestration layer shall support:

- Model initialization and configuration.
- Execution order and dependencies.
- Time synchronization.
- One-way data exchange.
- Two-way feedback coupling.
- Different time steps and execution frequencies.
- Different spatial resolutions.
- Checkpointing and restart where supported.
- Error reporting and failure handling.
- Reproducible run manifests.

Candidate interoperability technologies include HELICS, FMI, and mosaik. Domain-specific coupling technologies may also be used. These are candidates, not mandatory choices. Their suitability must be tested for the intended integration. No orchestration standard automatically resolves semantic differences between exchanged variables.

## 11. Shared semantics and multiscale operation

Independent models will differ in units, coordinate systems, reference frames, time conventions, identifiers, memory layouts, data schemas, and scale conventions.

The platform shall define explicit contracts and use established standards where suitable. It shall translate between representations without requiring every upstream model to adopt one internal format.

The architecture shall support different spatial and temporal scales. Examples include atomic, molecular, cellular, organism, ecosystem, planetary, stellar, galactic, and cosmological scales. It shall not require every subsystem to use the same resolution or time step.

Each model shall declare the regimes in which its results are intended to be valid. Future versions may support transitions between fine and coarse representations.

## 12. Validation and scientific integrity

Validation shall distinguish three questions:

1. **Mathematical consistency:** Is the mathematical model internally consistent under its stated assumptions?
2. **Implementation correctness:** Does the software implement the stated mathematical and computational method correctly?
3. **Empirical adequacy:** Does the model represent observations and experiments accurately enough for the stated purpose and regime?

Validation methods shall include, where applicable:

- Unit and dimensional checks.
- Schema and interface tests.
- Numerical sanity checks.
- Conservation properties.
- Stability and convergence tests.
- Deterministic replay.
- Benchmark comparison.
- Sensitivity analysis.
- Uncertainty analysis.
- Cross-model comparison.
- Empirical observation comparison.
- Reproducibility checks.

A model must not be called scientifically validated without a defined scope, benchmark or evidence basis, tolerances, and recorded result.

## 13. Evidence, uncertainty, and provenance

The platform shall record the origin and history of data, models, adapters, and simulation results.

For incorporated software, record at least:

- Project and repository.
- Version and commit hash.
- License.
- Original source paths where applicable.
- Integration method.
- Local modifications.
- Generated modifications.
- Adapter version.
- Date incorporated.

For experiments and simulation runs, record:

- Model versions and configurations.
- Adapter versions.
- Input data and their provenance.
- Parameters and initial conditions.
- Random seeds.
- Runtime and dependency environment.
- Execution settings.
- Output references.
- Validation results.
- Known uncertainties and limitations.

The system shall support reproducible manifests and machine-readable software bills of materials where appropriate.

## 14. Data and implementation architecture

The initial implementation may use the following technologies, subject to evaluation:

- Python for registry, validation, orchestration, and integration tooling.
- C++ or Rust for performance-critical components when justified.
- PostgreSQL for structured metadata and relationships.
- Zarr or HDF5 for multidimensional scientific data.
- Parquet for tabular data.
- Pint or an equivalent library for units and dimensional analysis.
- FastAPI for service interfaces.
- TypeScript and Three.js for interactive exploration.
- Cytoscape.js for relationship graphs.
- Plotly or equivalent tools for plots.
- Docker or Podman for isolated environments.
- pytest for automated tests.
- MkDocs or equivalent for documentation.

These are initial candidates, not permanent technology requirements. Choose based on tested requirements. Avoid adding infrastructure before a working use case requires it.

## 15. User interface

The planned interface shall include the following areas:

### 15.1 Reality Explorer

Navigate ontology entities, properties, states, processes, and relationships.

### 15.2 Relationship Explorer

Inspect connections between entities, models, processes, observations, and evidence.

### 15.3 Simulation Laboratory

Configure, run, monitor, and compare simulations. Show model versions, assumptions, parameters, and run provenance.

### 15.4 Evidence Observatory

Inspect observations, experiments, references, uncertainty, and validation results.

### 15.5 Theory Laboratory

Compare scientific representations, assumptions, predictions, limitations, and evidence without confusing a theory with the reality it describes.

The interface must expose uncertainty and limitations. It must not imply that a visualization is a direct or complete view of reality.

## 16. Initial scientific software candidates

The following projects are initial discovery candidates. Their inclusion does not establish current maintenance, license, compatibility, or scientific validity. Each must be researched and assessed before integration.

| Domain | Candidate projects |
|---|---|
| Astrophysics | AMUSE, AREPO |
| Fluids and physics | OpenFOAM, LAMMPS |
| Earth systems | ESMF, CESM |
| Chemistry and molecular simulation | Cantera, GROMACS, OpenMM |
| Systems biology | COPASI, PhysiCell |
| Neuroscience | NEURON, Arbor |
| Agent-based and complex systems | Mesa, NetLogo |
| Multiphysics | OpenModelica |
| Co-simulation and interoperability | HELICS, FMI, mosaik |

The registry shall preserve the distinction between a project, the capabilities it provides, and the specific use cases for which those capabilities are suitable.

## 17. Development roadmap

The roadmap is staged. Later stages depend on evidence from earlier stages.

- **0.1 — Foundations:** ontology foundations, registry schemas, candidate metadata, compatibility report schema, test harness, and documentation.
- **0.2 — Model integration:** research and assess candidate projects; implement the first adapters and interface checks.
- **0.3 — Orchestration:** connect independent models and test time synchronization and state exchange.
- **0.4 — Validation:** add benchmark workflows, uncertainty records, numerical checks, and scientific validation reports.
- **0.5 — Explorer:** build the first useful conceptual and simulation exploration interface.
- **0.6 — Cross-domain demonstration:** demonstrate a controlled integration across at least two scientific domains.
- **0.7 and later — Expansion:** extend the ontology, registry, adapters, domains, and multiscale capabilities based on validated needs.

## 18. Minimum viable product acceptance criteria

The initial platform shall be considered useful when it can:

1. Create and validate ontology entities and relationships.
2. Register scientific models with structured metadata.
3. Record unknown and unverified fields without inventing values.
4. Validate model and compatibility report schemas.
5. Run unit and dimensional checks for declared variables.
6. Assess at least two independent simulators.
7. Connect at least two simulators through explicit adapters.
8. Exchange a defined set of state variables.
9. Synchronize time for a documented use case.
10. Record versions, configurations, inputs, and provenance.
11. Reproduce a documented experiment within stated limits.
12. Compare results with a reference or benchmark.
13. Visualize relationships and simulation results.
14. Report failures and recover or stop safely when a component fails.

The MVP must demonstrate a real working integration, not only a diagram or a list of candidate libraries.

## 19. Governance and specification changes

This PRD is the baseline project specification.

Do not change it only because a different design seems attractive. When research, testing, or implementation provides evidence that a change is necessary:

1. Record the issue and the evidence.
2. Explain the effect on existing requirements and architecture.
3. Write an Architecture Decision Record (ADR) with alternatives and trade-offs.
4. Identify the exact proposed PRD amendment.
5. Obtain project-owner approval.
6. Update the PRD with a new version and change history.

The original baseline must remain available. Do not silently rewrite historical requirements.

## 20. Licensing and third-party software

The platform must review licenses before integrating or redistributing third-party code.

Distinguish external execution, package dependency, dynamic linking, static linking, source copying, source modification, and binary or source redistribution. Record uncertainty and request appropriate legal review where needed. Do not assume that all open-source licenses permit the same integration methods.

The platform's own license must be selected explicitly. Do not infer the project's license from the licenses of its dependencies.

## 21. Initial implementation priority

The first implementation priority is the scientific model registry and compatibility test suite.

They form the foundation for all later scientific integrations. Build them as working software with schemas, fixtures, automated tests, and evidence-oriented reports.

Do not begin by integrating many simulators. First prove that the platform can describe a model, validate its metadata, assess its interfaces, and record exactly what has and has not been demonstrated.

The original project principle remains:

> **Reuse established science. Build the missing connections.**
