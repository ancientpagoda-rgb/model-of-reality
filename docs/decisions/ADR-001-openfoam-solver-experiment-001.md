# ADR-001 — OpenFOAM solver selection for Experiment 001

**Status:** Accepted for the experiment baseline; runtime compatibility remains unverified.  
**Date:** 2026-12-10  
**Scope:** Experiment 001 only. This does not select a project-wide OpenFOAM standard.

## Decision

Use **OpenCFD OpenFOAM v2412, solver `reactingFoam`** as the flow and transport base for the first methane–air reacting-flow integration experiment. Pin the official source archive `OpenFOAM-v2412.tgz` with the release-published MD5 `9c15c28b30ae86cc47837a8110d8e601`.

Do not use OpenFOAM Foundation v14 `XiFluid` for this case.

## Evidence

- OpenCFD's v2412 combustion-solver reference lists `reactingFoam` as a combustion solver for chemical reactions and separately lists `chemFoam` as a single-cell chemistry comparison solver.
- The OpenCFD reactingFoam documentation describes a transient, compressible solver with pressure, velocity, temperature, and species fields, and identifies chemistry and combustion configuration.
- Foundation v14 release notes identify a rewritten `XiFluid` combustion solver. Its documented purpose is compressible premixed/partially-premixed RANS combustion. That model is not the laminar, detailed, species-resolved GRI-Mech flow solver required by this experiment.

## Configuration intent

- Set the turbulence model to laminar.
- Use the OpenCFD v2412 `reactingFoam` pressure-based compressible flow framework.
- Cantera 3.2.0 owns chemical kinetics through one adiabatic, constant-volume ideal-gas reactor per finite-volume cell.
- Disable or bypass OpenFOAM's internal chemistry integration and combustion source terms. Do not run OpenFOAM chemistry and Cantera chemistry for the same interval.
- Preserve one consistent energy convention. Cantera's constant-volume chemistry update conserves internal energy. Before implementing the flow-side exchange, inspect the exact v2412 `reactingFoam` energy equation and thermodynamics package. Define and test the conversion between Cantera internal energy and the OpenFOAM energy variable. Do not assume the OpenFOAM variable is internal energy.
- Use the exact OpenCFD v2412 source tree and build environment. Do not mix Foundation headers, libraries, solver names, or tutorials with this build.

## Source pin\n\n- Official source archive: https://dl.openfoam.com/source/v2412/OpenFOAM-v2412.tgz\n- Archive name: `OpenFOAM-v2412.tgz`\n- Release-published MD5: `9c15c28b30ae86cc47837a8110d8e601`\n- SHA-256 measured from the downloaded, MD5-verified archive: `c353930105c39b75dac7fa7cfbfc346390caa633a868130fd8c9816ef5f732cd`\n- Official release history: https://www.openfoam.com/download/release-history\n\nThe published checksum is MD5, so it is used only to identify the official release artifact and detect accidental mismatch. It is not a modern cryptographic integrity guarantee. Record a SHA-256 hash after downloading the archive before building it.\n\n## Why this choice

The experiment needs a compressible, multi-species finite-volume flow framework. The OpenCFD v2412 `reactingFoam` code line is a closer existing foundation than Foundation v14 `XiFluid`. It reduces the amount of flow-solver code that must be created. A custom extension will still be needed for the external Cantera operator split and validated exchange contract.

## Alternatives considered

1. **Foundation v14 `XiFluid`: rejected.** Its premixed/partially-premixed RANS flame-progress formulation does not meet the detailed laminar species-chemistry requirement.
2. **Custom Foundation v14 solver:** technically possible, but it requires more new solver work before the first integration test.
3. **OpenCFD v2412 `reactingFoam`: selected.** It supplies a closer compressible, reacting, species-field solver structure. Its exact chemistry bypass and energy coupling points still require source-level review and a clean build test.

## Source-level coupling findings\n\nThe OpenCFD v2412 API reference for `reactingFoam` confirms that its energy equation advances `thermo.he()` and includes the `Qdot` source. Its equation uses a pressure-work form selected by whether `he.name()` is `e` or not. The species equation calls `reaction->correct()`, obtains `reaction->Qdot()`, and adds `reaction->R(Yi)` to each active species equation.\n\nThis confirms two implementation requirements:\n\n1. The Cantera-owned chemistry path must bypass the OpenFOAM reaction-rate and heat-release contributions for the same interval. A normal `reactingFoam` chemistry update must not run in parallel with the Cantera reactor update.\n2. Select OpenFOAM `absoluteInternalEnergy` for this experiment. Cantera's `IdealGasReactor` returns the cell's absolute specific internal energy, so the intended mapping is `Cantera phase.int_energy_mass` to OpenFOAM `he` when `he` is configured as absolute internal energy. Generate OpenFOAM's per-species JANAF/NASA7 thermodynamic coefficients from the same pinned `gri30.yaml` mechanism. This avoids mixing different formation-energy reference states. The adapter must compare the two codes' mixture internal energy at a set of temperatures and compositions before it may update live cells. If the comparison fails, do not compensate with an undocumented offset; stop and revise the thermo mapping.\n\nThis energy-variable selection was superseded first by ADR-002 and then corrected by ADR-003 after checking the v2412 thermo registration. The selected `reactingFoam` uses `psiReactionThermo`; use its supported `sensibleEnthalpy` formulation and verify absolute internal energy from species absolute enthalpies. See [ADR-003](ADR-003-reactingfoam-thermo-mapping.md).\n\n## Verification still required

This decision selects the source line and solver name. It does **not** claim that the external Cantera coupling already works.

Before writing the adapter:
1. Pin the exact OpenCFD v2412 source revision and build dependencies.
2. Inspect `reactingFoam` species and energy equations in that revision.
3. Confirm a laminar case runs with built-in chemistry disabled.
4. Confirm the selected thermodynamics package and energy variable.
5. Follow ADR-003: use the supported `psiReactionThermo` sensible-enthalpy package, generate species JANAF/NASA7 data from the pinned Cantera mechanism, and verify equation-of-state density and absolute internal energy at representative states.

If these checks fail, create a new ADR before changing the solver choice.

## Sources

- OpenCFD OpenFOAM v2412 combustion solver reference: https://api.openfoam.com/2412/group__grpCombustionSolvers.html\n- OpenCFD v2412 reactingFoam energy equation: https://api.openfoam.com/2412/combustion_2reactingFoam_2EEqn_8H.html\n- OpenCFD v2412 reactingFoam species equation source: https://api.openfoam.com/2412/combustion_2reactingFoam_2YEqn_8H_source.html
- OpenFOAM thermophysical model energy choices: https://doc.openfoam.com/2212/tools/processing/models/thermophysical/
- OpenCFD v2412 energy model names: https://api.openfoam.com/2412/functions_e.html
- OpenCFD OpenFOAM v2212 reactingFoam solver overview (supporting solver role and fields): https://doc.openfoam.com/2212/tools/processing/solvers/rtm/combustion/reactingFoam/
- OpenFOAM Foundation v14 release notes: https://openfoam.org/version/14/
- OpenFOAM Foundation v14 XiFluid source guide: https://cpp.openfoam.org/v14/classFoam_1_1solvers_1_1XiFluid.html
