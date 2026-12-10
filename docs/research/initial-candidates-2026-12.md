# Initial candidate research — 2026-12-10

## Research scope

This is desk research. It verifies selected public source repositories, license texts, documented purpose, and interface claims. It does not test installation, runtime behavior, numerical correctness, coupling, or scientific validity. Each candidate has a linked `metadata_only` report because source metadata and license evidence were reviewed. No higher compatibility state is claimed.

## Cantera

- Canonical repository: https://github.com/Cantera/cantera
- Latest stable release identified through the official release notes and GitHub Releases API: 3.2.0, published 2025-11-17 in the release notes (2025-11-18 UTC on GitHub).
- Scientific scope: chemical kinetics, thermodynamic and transport properties, equilibrium, reactor networks, and one-dimensional flames.
- Documented interfaces: Python, C++, C, Fortran 90, and MATLAB. The current MATLAB toolbox is experimental. The legacy MATLAB interface was discontinued after 3.0.
- License: the repository's `License.txt` contains the three BSD conditions. The file does not state an SPDX identifier; the registry records BSD-3-Clause with that qualification.
- Maintenance evidence: latest repository commit observed 2026-12-09.
- Installation: official documentation describes Conda and pip for Python, packages for selected Linux distributions, and source builds. Python 3.10 or later is supported.
- Potential role: detailed chemical and thermodynamic submodels. Exact coupling variables and conservation behavior must be defined and tested.

Primary sources:
- https://github.com/Cantera/cantera
- https://github.com/Cantera/cantera/blob/main/License.txt
- https://cantera.org/stable/reference/index.html
- https://cantera.org/3.2/install/index.html
- https://cantera.org/stable/reference/releasenotes/v3.2.html
- https://cantera.org/stable/matlab/index.html

## OpenFOAM Foundation Edition

- Canonical repository for this record: https://github.com/OpenFOAM/OpenFOAM-14
- Edition/version: OpenFOAM Foundation Edition, version 14. Do not mix this record with the separately maintained OpenCFD edition.
- Scientific scope: mesh-based computational fluid dynamics and related continuum physics. The Foundation describes reacting flows, turbulence, heat transfer, solid dynamics, and electromagnetics.
- Main interfaces: case-based command-line applications and C++ libraries.
- License: the repository's `COPYING` states GNU GPL version 3, or any later version at the user's option.
- Maintenance evidence: latest repository commit observed 2026-12-09; the version 14 release is dated 2026-07-14 by the Foundation.
- Platform note: the Foundation's source compilation guide is Linux-focused. Its download page describes Windows via WSL and macOS via Multipass.
- Potential role: spatially resolved flow and transport fields. A Cantera coupling must define exchanged quantities, units, locations, time levels, and conservation rules.

Primary sources:
- https://github.com/OpenFOAM/OpenFOAM-14
- https://github.com/OpenFOAM/OpenFOAM-14/blob/master/COPYING
- https://openfoam.org/licence/
- https://openfoam.org/download/
- https://openfoam.org/download/source/downloading-source-code/
- https://openfoam.org/documentation/

## HELICS

- Canonical repository: https://github.com/GMLC-TDC/HELICS
- Purpose: multi-language, cross-platform co-simulation framework. It coordinates federates, exchanges values, and synchronizes simulation time.
- Critical distinction: HELICS does not itself simulate domain physics. It connects existing simulators. It is an integration framework, not a replacement for Cantera or OpenFOAM.
- Interfaces: C++ and C APIs, with documented bindings that include Python, Java, Octave, Julia, MATLAB, and Simulink. Some bindings are experimental. PyHELICS exposes the C API through CFFI.
- License: explicit BSD-3-Clause license in the repository.
- Latest release verified through the repository Releases API: v3.7.1, published 2026-11-21. Latest repository commit observed 2026-12-06.
- Examples: the official quick start includes a runnable two-federate Python example.
- Potential role: orchestration and transport for independent models. It does not define shared scientific semantics, units, coordinate transformations, conservation, or model validity.

Primary sources:
- https://github.com/GMLC-TDC/HELICS
- https://github.com/GMLC-TDC/HELICS/blob/main/LICENSE
- https://docs.helics.org/en/latest/
- https://docs.helics.org/en/latest/quick_start/quick_start_index.html
- https://docs.helics.org/en/latest/user-guide/index.html
- https://github.com/GMLC-TDC/pyhelics

## Initial architecture conclusion

The three projects are complementary rather than interchangeable:

1. Cantera supplies domain-specific chemistry and thermodynamics.
2. OpenFOAM supplies spatially resolved continuum-flow calculations.
3. HELICS can coordinate separate simulator processes and exchange time-stamped data.

This is a plausible integration test set, not proof that a direct Cantera–OpenFOAM–HELICS coupling already exists or will be scientifically valid. The first integration experiment should use a narrow physical case and define the coupling contract before writing an adapter.

## Open questions before runtime assessment

- Which exact OpenFOAM solver and Cantera reactor/chemistry configuration should define the first case?
- Is coupling one-way or two-way? What physical quantities are exchanged?
- What is the authoritative unit system and species naming convention?
- How are cell-centred and face-centred fields mapped?
- How are chemistry integration time steps synchronized with the CFD solver?
- Which conservation checks and reference benchmarks define acceptable error?
- Which exact versions, compiler toolchains, operating systems, and dependencies will be pinned?
