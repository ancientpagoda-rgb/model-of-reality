# Scientific model registry

The registry is the authoritative catalog of scientific software considered for integration. It records what a model does and what evidence exists about its interfaces and compatibility.

## Record requirements

Each record must identify:

- Stable ID, name, scientific domain, and model purpose.
- Canonical source repository and documentation.
- License and relevant dependency-license information.
- Programming language, runtime, platforms, and hardware requirements.
- Inputs, outputs, variable meanings, units, and data types.
- Spatial and temporal scales, coordinate systems, and time conventions.
- APIs, file formats, and interoperability standards.
- Validation benchmarks and supporting references.
- Assumptions, limitations, maintenance evidence, and assessment date.
- Compatibility state and links to test reports.

See [model.schema.json](schemas/model.schema.json) and [compatibility-report.schema.json](schemas/compatibility-report.schema.json).

## Evidence rules

Do not infer compatibility from a project description, a successful installation, or the existence of an API. Record the exact test, environment, version, result, and evidence.

Compatibility is multidimensional. A model may support data exchange while remaining scientifically unvalidated for a particular use.

## Candidate intake

Candidate software is not yet an approved integration. Research each candidate before assigning factual metadata or a compatibility status. Keep unknown fields explicitly unknown; do not guess.
