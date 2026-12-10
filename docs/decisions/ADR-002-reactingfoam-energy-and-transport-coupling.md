# ADR-002 — Energy and transport mapping for the Cantera–reactingFoam coupling\n\n> **Superseded:** Source review found that OpenCFD v2412 `reactingFoam` uses `psiReactionThermo`, while `absoluteEnthalpy` is registered in `psiuReactionThermo`. See [ADR-003](ADR-003-reactingfoam-thermo-mapping.md) for the corrected implementation.

**Status:** Superseded by ADR-003. Do not implement the absoluteEnthalpy selection in this ADR.  
**Date:** 2026-12-10  
**Supersedes:** The energy-variable selection in ADR-001 only. ADR-001 solver selection remains in force.

## Decision

Configure the OpenCFD v2412 reactingFoam thermophysical model to use **absoluteEnthalpy**. Cantera remains responsible for chemistry integration in adiabatic, constant-volume reactors.

After Cantera advances a cell, return:
- absolute specific enthalpy, `enthalpy_mass` (J/kg);
- mass-specific heat capacity, `cp_mass` (J/(kg K));
- dynamic viscosity, `viscosity` (Pa s);
- thermal conductivity, `thermal_conductivity` (W/(m K));
- mixture-averaged mass diffusion coefficients, `mix_diff_coeffs_mass` (m2/s);
- updated T, p, rho, and species mass fractions.

Map Cantera absolute enthalpy to OpenFOAM `thermo.he()` when configured as absolute enthalpy. Generate the OpenFOAM species JANAF/NASA7 data from the exact same pinned GRI-Mech 3.0 mechanism data. Verify mixture enthalpy and heat capacity at representative temperatures and compositions before live cell updates.

## Why absolute enthalpy

Cantera's cell reactor remains constant-volume and adiabatic. It conserves internal energy during the chemistry substep. The final state also has a well-defined absolute enthalpy, which Cantera exposes as `enthalpy_mass`. OpenFOAM's reactingFoam energy equation advances `thermo.he()`. Its source documentation shows a pressure-work branch selected by whether `he.name()` is `e`; the enthalpy branch uses `-dpdt`. The thermophysical model library supports `absoluteEnthalpy` as an energy choice.

This gives a direct, testable exchange quantity in the energy variable used by the selected flow solver. It avoids adding a separate chemical heat-release source. The formation-energy reference must match between the two codes; this is why both must use the same NASA7 coefficients.

## Chemistry source handling

OpenCFD v2412 reactingFoam's species equation calls `reaction->R(Yi)`; its energy equation includes `Qdot`. For this operator-split design:
- bypass OpenFOAM reaction-rate contributions;
- set the OpenFOAM reaction heat source to zero;
- apply Cantera-updated species and absolute enthalpy exactly once;
- do not add a second heat-release source.

With absolute enthalpy and matching species thermodynamics, chemical formation energy is already represented in the species enthalpies.

## Transport handling

The stock reactingFoam species equation uses `turbulence->muEff()` in its species diffusion Laplacian. This is a unity-Lewis-number-style approximation; it is not the species-specific Cantera mixture-averaged diffusion model.

The custom solver must replace that term with mass-averaged mixture-averaged fluxes. For each species:

```text
j_k_star = -rho * D_k * grad(Y_k)
j_k = j_k_star - Y_k * sum_j(j_j_star)
```

This correction enforces `sum_k(j_k) = 0` at each face. Use the Cantera mass-based mixture-averaged diffusion coefficients. Test the face-flux closure directly.

For the enthalpy equation, the conductive diffusion coefficient is `kappa / Cp` in the dynamic-diffusivity form used by the finite-volume equation. Use Cantera thermal conductivity and mass-specific heat capacity to construct it. Use Cantera dynamic viscosity in the momentum diffusion term. Do not silently retain OpenFOAM's default transport values if the case claims Cantera mixture-averaged transport.

## Required verification

1. Compare Cantera and generated OpenFOAM mixture absolute enthalpy at several T/Y states.
2. Compare Cantera and OpenFOAM mixture Cp at the same states.
3. Verify Cantera viscosity and conductivity are applied to momentum and energy transport.
4. Verify species diffusion flux correction gives zero summed face flux.
5. Verify no OpenFOAM reaction-rate or Qdot source is active during the Cantera chemistry step.
6. Run the one-cell chemistry test, then an OpenFOAM one-cell state-update test before any spatially coupled case.

## Sources

- OpenCFD v2412 reactingFoam energy equation: https://api.openfoam.com/2412/combustion_2reactingFoam_2EEqn_8H.html
- OpenCFD v2412 reactingFoam species equation: https://api.openfoam.com/2412/combustion_2reactingFoam_2YEqn_8H_source.html
- OpenFOAM thermophysical energy choices: https://doc.openfoam.com/2212/tools/processing/models/thermophysical/
- OpenCFD v2412 energy model names: https://api.openfoam.com/2412/functions_e.html
- Cantera 3.2 thermodynamic properties: https://cantera.org/3.2/python/thermo.html
- Cantera 3.2 mixture-averaged transport: https://cantera.org/3.2/python/transport.html
