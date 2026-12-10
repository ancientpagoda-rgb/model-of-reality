# Experiment 001 — Cantera baseline result

**Run date:** 2026-12-10  
**Cantera:** 3.2.0  
**CI run:** [48612192163](https://github.com/ancientpagoda-rgb/model-of-reality/actions/runs/48612192163)  
**Artifact:** [Cantera reference output](https://github.com/ancientpagoda-rgb/model-of-reality/actions/runs/48612192163/artifacts/16436681742)

## One-cell exchange test

**Result: PASS — 4 tests passed.**

The tests verified the request/response contract, species ordering and array sizes, a one-cell adiabatic constant-volume Cantera reactor, and the mass, elemental inventory, internal-energy, and mass-fraction checks. Negative tests rejected malformed species rows, duplicate cell IDs, and mismatched response identity.

## Standalone 1-D flame reference

**Result: SOLVED — numerical convergence not yet established.**

| Quantity | Result |
|---|---:|
| Mechanism | GRI-Mech 3.0 (gri30.yaml) |
| Mechanism SHA-256 | 06650b1e0ee0012f6903d5328b1bb218cb6007d07f8ebe375d18f24811039345 |
| Equivalence ratio | 1.000 |
| Unburned temperature | 298 K |
| Pressure | 100,000 Pa |
| Transport | Mixture-averaged, mass-gradient basis |
| Domain width | 0.030 m |
| Grid points | 197 |
| Laminar flame speed | 0.37612291 m/s (37.6123 cm/s) |
| Maximum temperature | 2229.61 K |

This result is close to the GRI-Mech 3.0 value reported by Mitu et al. (37.8 cm/s) and within 0.1123 cm/s of the upper experimental value (37.5 cm/s) reported by their two methods and vessels. This is a comparison, not proof of scientific validation. The experimental values are not a formal confidence interval.

## Remaining work

- Repeat the Cantera reference with tighter grid refinement.
- Test domain-length sensitivity.
- Record a convergence table and selected numerical tolerances.
- Do not treat the current 197-point result as a final reference until these checks pass.
- OpenCFD v2412 reactingFoam source/build, laminar configuration, chemistry bypass, energy-variable mapping, and HELICS exchange remain untested.
- The OpenFOAM adapter remains **not started**.


## Cantera-side adapter test

A later CI run ([48612922113](https://github.com/ancientpagoda-rgb/model-of-reality/actions/runs/48612922113)) passed **5 experiment tests**. This includes a two-cell batch test that advances independent constant-volume reactors in one Cantera reactor network and checks cell identity, response lengths, mass, and internal energy.

The JSON worker accepts one complete request object on standard input and writes one response object on standard output. It is a Cantera-side worker only. It is not yet connected to HELICS or OpenFOAM.


## Full experiment CI and OpenFOAM thermo export

The latest Experiment 001 workflow ([48613903014](https://github.com/ancientpagoda-rgb/model-of-reality/actions/runs/48613903014)) completed successfully:
- 7 experiment tests passed.
- Standalone Cantera flame reference solved.
- GRI-Mech NASA7 species thermodynamics export completed.
- Reference and generated OpenFOAM species data were uploaded as workflow artifacts.

The exporter tests compare the generated NASA7 polynomial coefficients against Cantera's species Cp and enthalpy functions. This verifies the coefficient extraction and ordering. It does **not** yet verify OpenFOAM's compiled JANAF implementation or the runtime field mapping.
