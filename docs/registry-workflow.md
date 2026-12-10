# Registry assessment workflow

## Commands

Run commands from the repository root after installing the project:

```bash
python -m pip install -e ".[dev]"
mor-registry list
mor-registry list --query chemistry
mor-registry validate
mor-registry new-report cantera --version 3.2.0 --os "Linux" --architecture "x86_64" --runtime "Python 3.11"
mor-registry add-check cantera-YYYY-MM-DD --id metadata-review --category metadata --status passed --summary "Reviewed canonical repository and documentation." --evidence "https://..."
mor-registry assess cantera-YYYY-MM-DD
```

The date in the report ID is generated on the day the report is created. Use the actual ID printed by the command. If `--version` is omitted, the workflow uses the version in the model record.

## Assessment procedure

1. Create or update a model record in `registry/records/`.
2. Create a report for one exact software version and environment.
3. Review the source, release, license, build requirements, and documentation before running candidate code.
4. Record each check with a unique ID, a category, a result, a short summary, and evidence.
5. Run `mor-registry assess REPORT_ID`. The workflow derives the compatibility state and updates the linked model record.
6. Run `mor-registry validate`. It checks record/report schemas, recomputes every report status from its checks, and verifies that each linked model record has the same status.
7. Commit the report and record together. Keep logs, test fixtures, dependency locks, and benchmark data with the report where practical.

## Status gates

The workflow uses cumulative gates. A later status requires every category in its gate to have at least one `passed` check with evidence. Every check, including failed and skipped checks, must include a summary and at least one evidence item. A failed or blocked check in a blocking category sets the result to `blocked`.

- `metadata_only`: metadata.
- `installable`: metadata, license, installation.
- `interface_verified`: installable gates plus interface.
- `data_exchange_verified`: interface gates plus schema, units, coordinates, time, serialization, transport, and exchange.
- `coupling_verified`: data-exchange gates plus coupling.
- `scientifically_validated`: coupling gates plus reproducibility, invariant, and benchmark.

A skipped check does not satisfy a gate. A `not_applicable` check can satisfy a gate only when its summary explains why the check does not apply and it includes evidence. A failed or blocked result in the same category overrides passed or not-applicable results. A benchmark failure does not automatically mean the software cannot run; it prevents the scientific-validation gate from being earned. Review the benchmark result and state its scope in report limitations.

## Important limits

- A status is evidence for one version, environment, interface, and use case. It is not a universal claim.
- The workflow checks whether evidence categories have passed. It does not judge whether the evidence is scientifically strong enough. Human review remains required.
- A model record must not be promoted to `scientifically_validated` based only on successful software tests. The benchmark must identify a reference dataset, metric, tolerance, and validity regime.
- Do not execute unreviewed candidate software on a trusted host. Use an isolated environment.
- Unknown facts remain unknown. Do not convert missing evidence into a pass.
