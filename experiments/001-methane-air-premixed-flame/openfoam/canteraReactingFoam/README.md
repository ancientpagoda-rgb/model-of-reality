# canteraReactingFoam — Experiment 001 source overlay

This overlay prepares a custom solver by copying the **pinned OpenCFD v2412**
`reactingFoam` source, then replacing its species and energy equation headers
and adding a Cantera state check.

## Build

Run inside an initialized OpenCFD v2412 shell:

```bash
source /path/to/OpenFOAM-v2412/etc/bashrc
bash experiments/001-methane-air-premixed-flame/openfoam/canteraReactingFoam/patch_thermodynamic_constant.sh
bash experiments/001-methane-air-premixed-flame/openfoam/canteraReactingFoam/build.sh
```

The script downloads the official source archive, checks its release-published
MD5, records the archive SHA-256, copies the stock solver to
`$WM_PROJECT_USER_DIR/applications/solvers/canteraReactingFoam`, applies this
overlay, and runs `wmake`.

The script refuses to patch an unexpected source layout. It does not modify
the downloaded source tree or the stock `reactingFoam` application.

## Cantera gas-constant compatibility patch

OpenCFD v2412 initializes `thermodynamic::RR` as a static scalar from its
default universal gas constant. A case-level `DimensionedConstants` override
does not update this cached scalar. The patch script changes the exact pinned
v2412 source line to Cantera's value (8314.46261815324 J/(kmol K)) and rebuilds
`libOpenFOAM`.

This modifies the OpenFOAM installation used by the current environment.
The script checks the v2412 version and expected source line before it writes.
Do not run it against another OpenFOAM release.

## Required OpenFOAM fields

At every time step, the external Cantera worker must write these fields into
the current time directory:

- `canteraT` — K
- `canteraP` — Pa
- `canteraRho` — kg/m3
- `canteraInternalEnergy` — J/kg
- `canteraY_<species>` — dimensionless mass fraction, one field per species
- `canteraD_<species>` — m2/s, one field per species, including the inert species
- `canteraKappa` — W/(m K)
- `canteraCpMass` — J/(kg K)

All field files must use the same mesh and cell ordering as the OpenFOAM case.
The builder also removes the stock OpenFOAM combustion-model construction,
Qdot field, and chemistry-dependent local-time-step limits. The remaining
local-time-step control uses the flow Courant limit. The current overlay uses file-backed fields as a test seam. It does
not yet contain a HELICS federate or JSON-to-OpenFOAM field writer.

## Implemented equations

- Species diffusion uses Cantera's mass-based mixture-averaged diffusion
  coefficients. The provisional Fickian face fluxes are corrected by
  subtracting the mass-fraction-weighted sum. The correction sum includes all
  species, including the inert species.
- The diagonal Fickian term is implicit. The correction term is explicit.
- The energy equation uses `canteraKappa/canteraCpMass` as its dynamic
  enthalpy-diffusion coefficient.
- The OpenFOAM reaction-rate and `Qdot` source terms are removed. Cantera owns
  chemistry for this experiment.
- The state updater sets T, p and Y, calls `thermo.correct()`, then checks
  equation-of-state density and absolute internal energy against Cantera.
- The solver retains the stock momentum stress closure for now. It does not
  yet use Cantera viscosity in the momentum equation.

## State-update timing

The builder inserts `CanteraStateUpdate.H` at the stock `reactingFoam.C`
state-refresh point: after the PIMPLE species, energy, and pressure correctors,
but before `rho = thermo.rho()` and the time-directory write. The solver has
already advanced `runTime` when it reads the Cantera fields. Therefore, the
file-backed worker must place all required fields in the active time directory
before this include is reached. A test that writes only into `0/` will not
exercise the state updater.

## Current limits

- Compile status: passed in the OpenCFD v2412 GitHub Actions container using the
  pinned source archive and the checked SHA-256.
- Runtime status: not yet tested. No one-cell OpenFOAM run or measured density
  and internal-energy parity result exists.
- Mesh support: 1-D orthogonal Experiment 001 mesh only.
- No HELICS communication, no live JSON reader/writer, and no parallel-domain
  field exchange.
- The overlay is an implementation starting point, not a validated solver.
