# Experiment 001 — Stoichiometric methane–air premixed flame

**Status:** Cantera reference and Python exchange tests pass; the custom OpenCFD v2412 `canteraReactingFoam` solver compiles. OpenFOAM runtime state parity, one-cell diffusion, HELICS integration, and spatial validation remain pending.  
**Purpose:** Define a narrow, reproducible test of spatial flow, detailed chemistry, transport, time coordination, and conservation before implementation.

## 1. Decision and scope

Use a one-dimensional, planar, laminar, adiabatic, premixed methane–air flame at ambient conditions.

The software roles are:

- **Cantera 3.2.0:** detailed gas chemistry, thermodynamics, mixture-averaged transport properties, and independent 1-D flame reference.
- **OpenCFD OpenFOAM v2412 `canteraReactingFoam`:** custom finite-volume flow and transport solver built from the pinned `reactingFoam` source. This is a different project and release line from OpenFOAM Foundation v14.
- **HELICS 3.7.1:** time coordination and message transport between the simulator processes.

The solver selection is recorded in [ADR-001](../../../docs/decisions/ADR-001-openfoam-solver-experiment-001.md). OpenCFD documents v2412 `reactingFoam` as a solver for combustion with chemical reactions and provides a compressible species-field formulation. Foundation v14 `XiFluid` is not selected because it is a premixed/partially-premixed RANS flame-progress model, not the detailed laminar GRI-Mech formulation required here.

**Coupling rule:** Cantera owns chemical kinetics in this experiment. OpenFOAM's internal chemistry integration and combustion source terms must be disabled or bypassed for the same coupling interval. Do not run two chemistry systems or add a second chemical heat-release source.

**Energy and transport rule:** OpenCFD v2412 `reactingFoam` uses `psiReactionThermo`; its `absoluteEnthalpy` mapping is not registered in that family. Use its supported `sensibleEnthalpy` formulation. Cantera supplies T, p, Y and absolute internal energy. OpenFOAM recalculates sensible enthalpy from T/Y, then checks density and absolute internal-energy parity using species absolute enthalpies. Use Cantera conductivity/Cp for energy diffusion and corrected mass-based mixture-averaged species fluxes. ADR-003 records the source-verified mapping.

The selection pins the official OpenCFD v2412 source archive and `reactingFoam`. Its release MD5 is `9c15c28b30ae86cc47837a8110d8e601`; the measured SHA-256 is `c353930105c39b75dac7fa7cfbfc346390caa633a868130fd8c9816ef5f732cd`. The custom `canteraReactingFoam` overlay now compiles in CI. Runtime state parity, one-cell diffusion, and exchange remain unverified.

### In scope

- One spatial dimension and one gas phase.
- Laminar, premixed, stoichiometric methane–air.
- Gas-phase chemistry with GRI-Mech 3.0.
- Mixture-averaged transport.
- No turbulence, radiation, soot, surface chemistry, heat loss, gravity, or charged species.
- A stationary flame in a flame-fixed frame. Set the inlet velocity from the independently computed Cantera laminar flame speed. This first case tests the coupled spatial solution; it does **not** independently predict flame speed.

### Out of scope

- General-purpose combustion integration.
- Turbulent combustion or multidimensional flame instabilities.
- Detailed pollutant validation outside the selected mechanism's scope.
- A universal OpenFOAM–Cantera adapter.
- Claims of scientific validation beyond this case and its stated conditions.

## 2. Physical case

| Parameter | Baseline |
|---|---:|
| Fuel | Methane, CH4 |
| Oxidizer | Dry air, O2:N2 = 1:3.76 molar |
| Equivalence ratio | 1.000 |
| Unburned temperature | 298 K |
| Initial pressure | 100,000 Pa (1 bar) |
| Mechanism | Cantera `gri30.yaml` (GRI-Mech 3.0) |
| Transport | Mixture-averaged |
| Domain | 0.030 m initial length; extend if boundary sensitivity is material |
| Geometry | Planar 1-D channel, unit cross-sectional area for normalization |
| Flow | Laminar, low-Mach, flame-fixed |
| Thermal boundary | Adiabatic |
| Gravity/radiation | Off |

The unburned molar composition is:

```text
CH4 : 1.0
O2  : 2.0
N2  : 7.52
```

This is stoichiometric methane with dry air. The mechanism file, its checksum, Cantera version, and complete species ordering must be recorded in every run manifest. GRI-Mech 3.0 is used here as a familiar integration-test mechanism; Cantera's reactor tutorial explicitly warns that it is not recommended for research use. This experiment cannot establish general predictive accuracy for methane combustion. Do not assume that a species index has the same meaning in both programs.

The 0.030 m length is an initial domain size, consistent with a documented Cantera flame example. It is not accepted as sufficient until the inlet/outlet boundary sensitivity test passes.

## 3. Model responsibilities and operator split

OpenFOAM owns the finite-volume mesh and advances the flow and transport equations. Cantera owns the local chemical-kinetics integration and supplies thermodynamic and transport properties for the current cell state.

At each coupling interval:

1. OpenFOAM advances the non-chemical transport/flow part to the agreed coupling time.
2. OpenFOAM sends cell state, cell identity, volume, mesh identity, and the exact time interval to Cantera.
3. Cantera creates or updates one homogeneous, adiabatic, constant-volume ideal-gas reactor per cell and integrates chemistry over that interval.
4. Cantera returns the updated temperature and mass fractions, plus the pressure implied by the equation of state. Cell volume and mass remain fixed during this chemistry substep.
5. OpenFOAM applies the returned cell state and continues its next flow/transport step.
6. Both federates record the same step ID and physical time.

This is a sequential operator-splitting method. It is not a fully implicit monolithic chemistry/flow solve. Its splitting error must be measured by reducing the coupling interval.

**Do not also add a separate heat-release source to the OpenFOAM energy equation for this operator-split path.** The Cantera reactor already updates temperature and composition through its adiabatic internal-energy balance. Adding a second chemical heat source would double-count chemical energy.

If the implementation later chooses a source-term coupling instead, it must define one consistent energy convention and receive a separate design review. Do not mix the two methods.

## 4. Exchanged data contract

The canonical exchange is a complete cell-state snapshot. Use a HELICS message endpoint for the snapshot, with a versioned JSON envelope and arrays. HELICS message payloads do not provide automatic scientific unit or mesh semantics. The envelope must carry them explicitly. A future binary payload may replace JSON only after the same contract tests pass.

### 4.1 OpenFOAM → Cantera

| Field | Meaning | Unit / representation | Required |
|---|---|---|---|
| `contract_version` | Exchange schema version | string | Yes |
| `run_id` | Unique run identifier | string | Yes |
| `mesh_id` | Stable mesh fingerprint | string | Yes |
| `step_id` | Monotonic coupling-step number | int64 | Yes |
| `time_start` | Start of chemistry interval | s | Yes |
| `delta_t` | Chemistry integration interval | s | Yes |
| `cell_ids` | Stable OpenFOAM cell labels | int64[] | Yes |
| `x_centres` | Cell-centre coordinate along flame axis | m[] | Yes |
| `cell_volumes` | Cell volumes | m3[] | Yes |
| `density` | Cell mass density | kg/m3[] | Yes |
| `temperature` | Cell temperature | K[] | Yes |
| `pressure` | Cell thermodynamic pressure | Pa[] | Yes |
| `mass_fractions` | Species mass fractions in declared species order | dimensionless 2-D array | Yes |
| `species_names` | Exact mechanism species order | string[] | Yes |
| `mechanism_id` | Mechanism identity and checksum | object | Yes |

Velocity is not an input to a homogeneous chemistry reactor. OpenFOAM retains velocity and face fluxes. The run manifest still records the flow field.

### 4.2 Cantera → OpenFOAM

| Field | Meaning | Unit / representation | Required |
|---|---|---|---|
| `contract_version`, `run_id`, `mesh_id`, `step_id` | Echoed identity fields | Same as request | Yes |
| `time_end` | End time of completed chemistry interval | s | Yes |
| `cell_ids` | Cell labels in the same order | int64[] | Yes |
| `temperature` | Temperature after chemistry substep | K[] | Yes |
| `pressure` | EOS pressure after chemistry substep | Pa[] | Yes |
| `density` | Density after chemistry substep; unchanged for fixed-volume cell | kg/m3[] | Yes |
| `mass_fractions` | Updated species mass fractions | dimensionless 2-D array | Yes |
| `viscosity` | Dynamic viscosity | Pa s[] | Yes |
| `thermal_conductivity` | Thermal conductivity | W/(m K)[] | Yes |
| `mass_diffusion_coefficients_mass` | Mixture-averaged, mass-based species diffusivities | m2/s 2-D array | Yes |
| `integrator_status` | Per-cell integration success/failure | enum[] | Yes |
| `mechanism_id` | Mechanism identity and checksum | object | Yes |

The OpenFOAM transport implementation must use the returned transport properties with a documented mixture-averaged mass-flux correction so that the sum of species diffusion fluxes is zero. Cantera 3.2.0 documents `mix_diff_coeffs_mass` as the mixture-averaged diffusion coefficients that relate diffusive mass fluxes to gradients in species mass fractions. Use that property, not `mix_diff_coeffs` or `mix_diff_coeffs_mole`, unless a separately tested conversion is defined.

### 4.3 Species and field conventions

- The canonical composition variable is **mass fraction** (Y_k), not mole fraction (X_k).
- Species order is the exact order returned by the pinned mechanism file. Include the ordered names in every payload or reference them through a content-addressed mechanism manifest.
- Each cell has one value for each species.
- Require (sum_k Y_k = 1), within the declared numerical tolerance.
- Negative mass fractions are an error. Do not silently clip them and continue.
- Use SI units throughout the adapter boundary.
- Store all floating-point values as IEEE-754 binary64.
- Reject NaN, infinity, duplicate cell IDs, missing cells, wrong array lengths, unknown species, and stale step IDs.

## 5. Spatial mapping

The physical domain is one-dimensional along (x). The OpenFOAM mesh is a 1-D finite-volume mesh represented with one cell in each transverse direction and the appropriate empty boundary treatment.

- Coordinate origin: inlet plane, (x=0).
- Positive direction: inlet to outlet.
- Cell location: volume centroid (x_i).
- Cell measure: actual finite-volume cell volume (V_i).
- Cell identity: OpenFOAM cell label plus mesh fingerprint. Cell labels alone are not stable across remeshing.
- No interpolation is allowed between different mesh IDs.

For the first coupling, OpenFOAM sends each cell's own volume-averaged state to its matching Cantera reactor. Cantera returns one state for that same cell. This is a one-to-one cell mapping; it does not require spatial interpolation.

For comparison with Cantera's nonuniform 1-D flame grid, project Cantera profiles onto OpenFOAM cell volumes using a conservative finite-volume projection. Do not compare values at nearest grid points. Record the projection method and verify that integrated species and enthalpy quantities are preserved.

Initial grid study: 200, 400, and 800 uniform OpenFOAM cells. These are test levels, not a claim that 800 cells are sufficient. Repeat with a longer domain if the inlet or outlet affects the flame profile.

## 6. Time coordination

HELICS controls the common simulated time. Its time requests and grants must not be confused with wall-clock time.

- Simulation time starts at (t=0) s.
- Each chemistry message describes exactly one interval ([t_n,t_{n+1}]).
- `step_id` increases by exactly one.
- `time_end = time_start + delta_t`, within the agreed floating-point time tolerance.
- Cantera must not return a result for a different step, mesh, or run.
- OpenFOAM may subcycle its own flow solver, but it must reach the requested HELICS grant time before it sends the chemistry state.
- The first implementation uses a fixed coupling interval. Select its value only after the OpenFOAM Courant limit and Cantera chemistry integration error are measured.
- Repeat the case with coupling interval (Delta t_c), (Delta t_c/2), and (Delta t_c/4). The flame profile and integral quantities must converge.
- A failed or late chemistry response stops the coupled run. Do not reuse an old chemistry result silently.

Use HELICS message endpoints for the cell arrays. HELICS publications/subscriptions remain suitable for scalar run status and diagnostics. HELICS supports explicit time coordination; its interface configuration also carries names, types, units, and time-step settings. Unit conversion must not replace the adapter's own dimensional validation.

## 7. Conservation and numerical checks

All checks are recorded per run, with residual definition, normalization, tolerance, and measured value.

### 7.1 Chemistry-substep checks

For each cell, before and after Cantera chemistry integration:

1. **Mass:** fixed cell mass and volume; density is unchanged by the constant-volume chemistry substep.
2. **Mass fractions:** (sum_k Y_k = 1), and (Y_k geq 0).
3. **Elements:** carbon, hydrogen, oxygen, and nitrogen atom inventories are conserved.
4. **Internal energy:** adiabatic constant-volume internal energy is conserved to the Cantera integrator tolerance.
5. **Mechanism identity:** species and reaction mechanism checksum do not change during a run.

Initial target tolerances for unit tests:
- Mass-fraction sum: absolute error (leq 10^{-10}).
- Element inventory: relative error (leq 10^{-8}), with a documented denominator floor for trace elements.
- Internal-energy drift: relative error (leq 10^{-8}), unless Cantera's documented solver tolerances require a justified adjustment.

These are proposed engineering gates. Confirm them with the pinned solver and avoid treating them as measured performance.

### 7.2 Flow and transport checks

1. **Continuity:** inlet and outlet mass flow rates agree at steady state.
2. **Species:** integrated inlet/outlet species flux difference agrees with integrated net chemical production. Include convective and diffusive face fluxes.
3. **Elements:** integrated elemental flux is conserved across the domain.
4. **Energy:** total enthalpy/energy flux balance includes convection, conduction, species-diffusion enthalpy transport, and kinetic energy as required by the selected OpenFOAM energy formulation. No separate reaction heat term is added to the operator-split path.
5. **Transport flux closure:** (sum_k j_k = 0) at every face for the mass-averaged mixture-diffusion formulation.
6. **Pressure:** pressure remains within the declared low-Mach operating range; report maximum and minimum pressure and pressure drop.
7. **Numerics:** report maximum Courant number, nonlinear residuals, chemistry integrator failures, and grid/time-step convergence.

Initial target for steady global mass-flow imbalance: relative error (leq 10^{-4}). Tighten or justify this value after the baseline solver run. Do not hide failed balances by renormalizing output after the fact.

## 8. Reference calculations and empirical evidence

### Reference A — Cantera 1-D flame

Run Cantera 3.2.0 `FreeFlame` with:

- `gri30.yaml` (integration-test mechanism; not a recommended research mechanism)
- (phi=1.0)
- (T_u=298 mathrm{K})
- (p=100{,}000 mathrm{Pa})
- `mixture-averaged` transport
- adiabatic, freely propagating premixed flame
- documented grid-refinement and solver tolerances, followed by a refinement study

Save the complete solution, flame speed, grid, species profiles, temperature profile, heat-release profile, mechanism checksum, and solver settings. This is a numerical cross-code reference, not independent experimental validation.

Cantera's documentation includes a freely propagating methane–air flame example and documents its 1-D flame models. Its example's quick refinement settings are explicitly not suitable as publication-quality settings; therefore, this experiment requires a convergence study.

### Reference B — experimental laminar burning velocity

Use Mitu, Movileanu, and Giurcan (2022), *The Laminar Burning Velocities of Stoichiometric Methane–Air Mixture from Closed Vessels Measurements*, Energies 15(14), 5058, DOI: 10.3390/en15145058.

At (phi=1.0), (p_0=1) bar, and (T_0=298) K, the paper reports experimental values from 35.3 to 37.5 cm/s using two analysis methods and different vessels. It also reports a GRI-Mech 3.0 calculation of 37.8 cm/s. These values are a comparison envelope, not a universal acceptance interval or a formal confidence interval.

The paper notes that experimental values differ by method and apparatus. Record the selected experimental value, method, vessel, uncertainty, and source table before calculating a normalized error.

### Reference C — conservation and profile comparisons

- Compare OpenFOAM and Cantera temperature and major-species profiles after conservative spatial projection.
- Align profiles by a declared flame marker, initially the maximum heat-release location.
- Compare unburned and burned states, flame thickness, peak temperature, peak heat-release location, and major-species outlet values.
- Compare OH and other radicals as diagnostic profiles, not as standalone validation criteria.
- Compare flame speed with the experimental dataset only when the numerical setup actually predicts it. In this flame-fixed test, inlet speed is prescribed from Cantera, so the OpenFOAM run does not independently predict flame speed.

## 9. Acceptance gates

The experiment passes only if all relevant gates pass:

1. **Contract:** all payloads validate; units, species order, cell IDs, mesh ID, and time are correct.
2. **Chemistry:** per-cell reactor integration succeeds and passes mass, element, and internal-energy checks.
3. **Spatial mapping:** no cells are lost or duplicated; conservative projection passes.
4. **Time:** no stale, out-of-order, or mismatched-step exchange; reducing the coupling interval converges.
5. **Transport:** mixture-averaged diffusion and heat/viscous transport are implemented consistently with the selected Cantera model.
6. **Flow:** continuity, species, element, and total-energy balances pass.
7. **Cross-code:** the coupled profile agrees with the Cantera 1-D reference within predeclared numerical tolerances.
8. **Empirical:** the Cantera reference is compared with the experimental evidence, with differences and uncertainties reported.

Do not assign `coupling_verified` until the specific OpenFOAM–Cantera–HELICS configuration passes the technical gates. Do not assign `scientifically_validated` until the empirical comparison, uncertainty analysis, and validity scope are approved.

## 10. Implementation order (adapter remains unstarted)

1. Pin and checksum Cantera 3.2.0, GRI-Mech, OpenCFD OpenFOAM v2412 source/build, HELICS 3.7.1, compiler, and runtime environment.
2. Inspect the exact OpenCFD v2412 `reactingFoam` species and energy equations. Confirm laminar operation with built-in chemistry disabled and define the energy conversion.
3. Run `cantera_reference.py` and save the Cantera-only 1-D flame benchmark artifact.
4. Run `tests/experiment001/test_one_cell_exchange.py`; validate the one-cell exchange and conservation checks.
5. Test HELICS message delivery, time grants, step identity, and failure handling with mock federates.
6. Only after steps 1–5 pass, implement the OpenFOAM-side cell export/import and conservative field mapping.
7. Run a small coupled case; then perform grid, domain-length, and coupling-step refinement.
8. Record the result in a versioned compatibility report.

No adapter code should be written until steps 1–6 are specified and the OpenFOAM solver/energy formulation is confirmed.

## 11. Implementation files\n\n- Solver decision: [ADR-001](../../../docs/decisions/ADR-001-openfoam-solver-experiment-001.md)\n- Initial energy mapping (superseded): [ADR-002](../../../docs/decisions/ADR-002-reactingfoam-energy-and-transport-coupling.md)\n- Corrected v2412 thermodynamic mapping: [ADR-003](../../../docs/decisions/ADR-003-reactingfoam-thermo-mapping.md)\n- Solver overlay: [canteraReactingFoam](openfoam/canteraReactingFoam/README.md)\n- Standalone reference: `cantera_reference.py`\n- Exchange contract validator: `exchange.py`\n- Cantera batch adapter: `cantera_adapter.py`\n- NASA7-to-OpenFOAM thermodynamics exporter: `generate_openfoam_thermo.py`\n- NASA7 export tests: `tests/experiment001/test_openfoam_thermo_export.py`\n- JSON worker process: `cantera_worker.py` (one request/response; no HELICS transport yet)\n- One-cell tests: `tests/experiment001/test_one_cell_exchange.py`\n- Batch adapter tests: `tests/experiment001/test_cantera_adapter.py`\n- CI workflow: `.github/workflows/experiment-001.yml`
- Baseline result: [2026-12-10 Cantera baseline](results/2026-12-10-cantera-baseline.md)\n\n## 12. Primary sources

- Cantera 3.2.0 freely propagating methane–air flame example: https://cantera.org/stable/examples/python/onedim/flame_initial_guess.html
- Cantera 1-D flame model reference: https://www.cantera.org/stable/reference/onedim/index.html
- Cantera 3.2.0 1-D reacting-flow API: https://www.cantera.org/stable/python/onedim.html
- Cantera 3.2.0 ideal-gas constant-volume reactor: https://www.cantera.org/3.2/python/zerodim.html
- Cantera 3.2.0 reactor tutorial and GRI-Mech qualification: https://www.cantera.org/3.2/userguide/reactor-tutorial.html
- Cantera 3.2.0 ideal-gas reactor energy and control-volume formulation: https://www.cantera.org/3.2/reference/reactors/ideal-gas-reactor.html
- Cantera 3.2.0 mass-based mixture-averaged diffusion coefficients: https://cantera.org/3.2/python/transport.html
- OpenFOAM Foundation v14 release notes: https://openfoam.org/version/14/
- OpenFOAM Foundation v14 XiFluid source guide: https://cpp.openfoam.org/v14/classFoam_1_1solvers_1_1XiFluid.html
- HELICS interface configuration: https://docs.helics.org/en/latest/user-guide/fundamental_topics/interface_configuration.html
- HELICS timing configuration: https://docs.helics.org/en/latest/user-guide/fundamental_topics/timing_configuration.html
- HELICS federates: https://docs.helics.org/en/latest/user-guide/fundamental_topics/federates.html
- Mitu et al. (2022), experimental and GRI-Mech reference data: https://www.mdpi.com/1996-1073/15/14/5058
- OpenFOAM Foundation source repository for the selected release: https://github.com/OpenFOAM/OpenFOAM-14

## 13. Open technical questions

These are blocking questions for implementation, not reasons to change the project architecture:

- Confirm the exact OpenCFD v2412 `reactingFoam` source extension point for externally integrated chemistry.
- Confirm whether OpenCFD v2412 `reactingFoam` uses sensible enthalpy, internal energy, or another energy variable; verify the conversion from Cantera's constant-volume reactor state.
- Confirm the exact Cantera 3.2.0 mass-based mixture-averaged diffusion API and its relationship to the selected OpenFOAM face-flux formulation.
- Select coupling interval only after a time-step study.
- Set final numerical tolerances from solver behavior and reference uncertainty, not from arbitrary defaults.
