# ADR-003 — Thermodynamic mapping for the v2412 reactingFoam coupling

**Status:** Accepted for Experiment 001; v2412 compilation passed in CI; runtime verification pending.  
**Date:** 2026-12-10  
**Supersedes:** ADR-002's selection of `absoluteEnthalpy`. ADR-001's solver selection remains unchanged.

## Finding that requires correction

OpenCFD v2412 `reactingFoam/createFields.H` constructs `psiReactionThermo`. In v2412, the `absoluteEnthalpy` and `absoluteInternalEnergy` thermodynamic mappings are registered by `psiuReactionThermo`, not by the `psiReactionThermo` family used by this solver. The `psiReactionThermo` registration includes `sensibleEnthalpy` and `sensibleInternalEnergy` combinations.

Therefore, do not configure stock `reactingFoam` with `absoluteEnthalpy` and assume it is supported. Do not change the solver's thermo class to `psiuReactionThermo` without a separate review of its compatibility with the compressible turbulence and reaction-model APIs.

## Decision

Keep the selected OpenCFD v2412 `reactingFoam` and its supported `psiReactionThermo` family. Configure the solver with **`sensibleEnthalpy`** and the generated GRI-Mech 3.0 JANAF/NASA7 species thermodynamics.

Cantera owns the chemistry step. At each coupling time, it returns:
- temperature, pressure, density and mass fractions;
- absolute internal energy (for a cross-code conservation check);
- Cp, thermal conductivity, viscosity and species mixture-averaged mass diffusion coefficients.

The OpenFOAM state updater sets T, p and each species mass fraction from the Cantera result. It then rebuilds the OpenFOAM sensible-enthalpy field with `thermo.he() = thermo.he(p, thermo.T())` before calling `thermo.correct()`. This is required because `hePsiThermo` treats `he` as its solved energy variable; retaining the pre-coupling `he` field can move T away from the imported Cantera state. The updater then verifies density and absolute internal-energy parity.

Do **not** assign Cantera's absolute enthalpy directly to `thermo.he()`: with `sensibleEnthalpy`, `thermo.he()` is sensible enthalpy, not absolute enthalpy. OpenFOAM recalculates its sensible enthalpy from the updated T and composition.

For an independent energy parity check, calculate the OpenFOAM mixture absolute internal energy from the species absolute enthalpies:
`u_abs = sum_k(Y_k * composition.Ha(k,p,T)) - p/rho`.
Compare this with Cantera `int_energy_mass`. This expression is for the ideal-gas mixture used in Experiment 001.

## Thermodynamic constant and temperature-range parity

The first one-cell runtime measured an effective OpenFOAM gas constant of
8.31447006650545 J/(mol K), inferred from its `psi` field and the measured
mixture molecular weight. Cantera uses 8.31446261815324 J/(mol K). The
relative difference is approximately 8.96e-7 and explains the observed
density and absolute internal-energy parity errors.

A case-level `DimensionedConstants` override was tested but did not
change the effective value. OpenCFD v2412 caches
`thermodynamic::RR = 1000*physicoChemical::R.value()` as a static scalar.
The override updates `physicoChemical::R` but cannot update that cached
`RR` value.

The supported build path therefore applies a one-line patch to the pinned
v2412 `thermodynamicConstants.C` source and rebuilds `libOpenFOAM` with
`thermodynamic::RR = 8314.46261815324` J/(kmol K). The patch script checks
the exact source line and refuses an unexpected version or source layout.
This aligns the ideal-gas equation of state and NASA thermodynamic
calculations with Cantera. It does not change the physical experiment.

For species whose Cantera NASA7 metadata begins at 300 K, the generated
OpenFOAM dictionary sets `Tlow` to 298 K for this experiment. The NASA7
coefficients are unchanged. This permits OpenFOAM to evaluate the same
polynomial at the specified 298 K unburned state instead of clamping it to
300 K. The maximum lower-bound extension is 2 K.

## Species diffusion

The solver reads one mass-based mixture-averaged diffusion coefficient field `canteraD_<species>` per species. On each face, form the provisional mass flux:
`j*_k = -rho_f * D_k,f * snGrad(Y_k) * area_f`.

Apply the mass-average correction:
`j_k = j*_k - Y_k,f * sum_j(j*_j)`.

This makes the sum of corrected species diffusion fluxes zero on each face, to floating-point roundoff. The implementation uses the implicit diagonal species diffusion operator plus the explicit correction flux. The first supported mesh is the 1-D orthogonal mesh in Experiment 001. Non-orthogonal correction and general multidimensional support are out of scope until separately tested.

The inert species remains reconstructed by mass-fraction closure, as in the stock solver. The sum used in the correction includes **all** species, including the inert species.

## Energy and transport equations

Keep the v2412 `reactingFoam` sensible-enthalpy equation structure. Replace its default thermal diffusion coefficient with `canteraKappa/canteraCpMass`. Remove the OpenFOAM reaction heat source from this solver path: Cantera's T/Y state update already includes the adiabatic chemistry energy change. Retain the pressure-work term and the normal finite-volume options.

This initial patch does not yet replace the momentum equation's viscosity closure. The stock turbulence-model stress term remains in place and must not be described as Cantera viscosity coupling. A later step must either supply Cantera viscosity to the laminar transport model or replace the stress term and test it.

## Required gates

1. [x] Compile the overlay against the exact OpenCFD v2412 source archive in CI (run 48620439286; runtime is not covered by this result).
2. Verify that the selected thermophysical dictionary instantiates `psiReactionThermo` with `sensibleEnthalpy` and JANAF.
3. Verify species absolute enthalpy and mixture Cp parity against Cantera over representative T/Y states.
4. Verify the state updater's density and absolute internal-energy checks.
5. Verify zero-sum corrected face diffusion flux, including the inert species.
6. Run the one-cell OpenFOAM state-update case before any spatially coupled flame.

A successful Python contract test does not satisfy any OpenFOAM compile or runtime gate.

## Sources

- OpenCFD v2412 reactingFoam `createFields.H`: https://api.openfoam.com/2412/solvers_2combustion_2reactingFoam_2createFields_8H.html
- OpenCFD v2412 `psiReactionThermo` registrations: https://api.openfoam.com/2412/psiReactionThermos_8C.html
- OpenCFD v2412 `psiuReactionThermo` registrations: https://api.openfoam.com/2412/psiuReactionThermos_8C_source.html
- OpenCFD v2412 species enthalpy API: https://api.openfoam.com/2412/classFoam_1_1basicSpecieMixture.html
- OpenCFD v2412 reactingFoam energy equation: https://api.openfoam.com/2412/combustion_2reactingFoam_2EEqn_8H.html
- OpenCFD v2412 reactingFoam species equation: https://api.openfoam.com/2412/combustion_2reactingFoam_2YEqn_8H_source.html
- Cantera 3.2 thermodynamic properties: https://cantera.org/3.2/python/thermo.html
- Cantera 3.2 mixture-averaged transport: https://cantera.org/3.2/python/transport.html
